import concurrent.futures
from copy import deepcopy
import torch
import pandas as pd
import os
import numpy as np
from sklearn.model_selection import train_test_split

from src.calibration import calibrate_gamma_precomputed
from src.utils import KuaiHarmDataset, process_user, process_user_only_model
from src.utils import process_user_with_ids, process_user_only_model_with_ids
from src.utils import obtain_prediction_from_precomputed
from src.utils import synthetic_classifier_predictions_random

from src.score_functions import HarmScoreMethod, NaiveScoreMethod

from tqdm import tqdm
from argparse import ArgumentParser

import pandas as pd
import pickle
import zlib

DEVICE = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")

def extract_only_top_users(data, user_type="hard"):
    
    # Aggregate user information
    user_flag_ratio = data.groupby('user_id').agg(
        total_videos=('video_id', 'count'),
        flagged_videos=('is_hate', 'sum')
    )

    # Calculate the flagged ratio
    user_flag_ratio['flag_ratio'] = (user_flag_ratio['flagged_videos'] / user_flag_ratio['total_videos'])*100

    # Get either "hard" users (1st quantile) or "easy" users (3rd quantile)
    if user_type == "hard":
        flag_treshold = np.quantile(1-user_flag_ratio.flag_ratio.values, 0.25)
        hard_users = user_flag_ratio[1-user_flag_ratio.flag_ratio <= flag_treshold].reset_index()
    elif user_type == "easy":
        flag_treshold = np.quantile(user_flag_ratio.flag_ratio.values, 0.75)
        hard_users = user_flag_ratio[user_flag_ratio.flag_ratio <= flag_treshold].reset_index()
    
    print(f"Total Users for H > {1-flag_treshold}: ", len(hard_users.user_id.unique()))

    return hard_users.user_id.unique()

# Main Execution
if __name__ == "__main__":

    parser = ArgumentParser()
    parser.add_argument("--runs", type=int, default=10)
    parser.add_argument("--epoch", type=int, default=10, help="Epoch we want to consider")
    parser.add_argument("--cores", type=int, default=4)
    parser.add_argument("--accuracy-of-ranker", type=float, default=-1, help="How accurate the ranker should be (only synthetic case)")
    parser.add_argument("--beta", type=float, default=-1.0, help="Filter threshold for property 1 (negative numbers means no threshold)")
    parser.add_argument("--dataset", type=str, choices=["kuairand", "movielens"], default="kuairand", help="Dataset we want to train our models on.")
    parser.add_argument("--base-harm", type=float, choices=[0.3, 0.2, 0.1, 0.05], default=0.3,
                    help="Base harmfulness (it works only for the movielens example)")
    parser.add_argument("--score-model", type=str, default="sigformer", choices=["ncf", "ncfharm",
                                                    "lightgcl",
                                                    "sigformer",
                                                    "gformer",
                                                    "siren"])
    parser.add_argument("--score-type", type=str, choices=["naive", "harm", "globalharm"], default="subtraction")
    parser.add_argument("--method", type=str, choices=["replace", "remove", "hybrid"], default="remove")
    parser.add_argument("--use-single-stage-ranker", default=False, action="store_true",
                        help="Whether to use a single stage ranker which uses the same scores both for risk-control and ranking")
    parser.add_argument("--run-ids", type=int, nargs="+", default=None, help="[group_crc] Explicit list of run ids (overrides --runs)")
    parser.add_argument("--tag", type=str, default="group_crc", help="[group_crc] suffix of the output files")
    parser.add_argument("--users", default="all", type=str, choices=["all", "hard", "easy"], help="Pick the users more likely to report videos")
    args = parser.parse_args()

    # Fix for reproducibility
    torch.manual_seed(42)
    np.random.seed(42)

    # Collaborative Filter, no further features
    num_genres = 1

    # Set which will contain all results
    full_evaluation_results = []

    calibration_curves_rows = []
    run_ids = args.run_ids if args.run_ids is not None else list(range(args.runs))
    for run_id in run_ids:
        
        # Read the training and test/calibration data
        train_data = pd.read_table(f"./methods/{args.dataset}/training/train_{run_id}_False_{args.base_harm}.txt",
                                   header=None,
                                   sep=' ',
                                   names=["user_id", "video_id", "is_hate", "fraction_play_time", "is_hate_y", "fraction_play_time_y"])
        temp_data = pd.read_table(f"./methods/{args.dataset}/training/test_calibration_{run_id}_False_{args.base_harm}.txt", header=None, sep=' ',
                                  names=["user_id", "video_id", "is_hate", "fraction_play_time", "NONE", "NONE2"])
        
        # Consider only a certain split of users (e.g., hard users)
        # and filter the data accordingly.
        # We keep training/calibration fixed, but we just change the
        # test data.
        # [group_crc] Groups are defined ONLY from the training data, using the
        # same function as the original code (extract_only_top_users).
        hard_users_idx = set(extract_only_top_users(train_data, "hard").tolist())
        easy_users_idx = set(extract_only_top_users(train_data, "easy").tolist())
        overlap = hard_users_idx & easy_users_idx
        print(f"[group_crc] hard={len(hard_users_idx)} easy={len(easy_users_idx)} overlap={len(overlap)}")
        # Users in both groups (ties at the 75th percentile) are put in "hard"
        # for calibration (more conservative). Users in no group use the global threshold.
        easy_only_idx = easy_users_idx - hard_users_idx

        def group_of(u):
            if u in hard_users_idx:
                return "hard"
            if u in easy_only_idx:
                return "easy"
            return "other"

        with open(f"./methods/{args.dataset}/results/test_{run_id}_{args.score_model}_False_{args.base_harm}_{args.epoch}.zlib.pickle", 'rb') as f:
            compressed_data = f.read()
            predicted_harmfulness_scores = pickle.loads(zlib.decompress(compressed_data))
        
        # Load NCF data if we are using a two-stage recommender
        if not args.use_single_stage_ranker:
            with open(f"./methods/{args.dataset}/results/test_{run_id}_ncf_False_{args.base_harm}_{args.epoch}.zlib.pickle", 'rb') as f:
                compressed_data = f.read()
                predicted_watch_time = pickle.loads(zlib.decompress(compressed_data))
        else:
            # Use the same scores as for the harmfulness
            predicted_watch_time = deepcopy(predicted_harmfulness_scores)

        num_users = max(
            train_data["user_id"].max(),
            temp_data["user_id"].max()
        )+1
        num_items = max(
            train_data["video_id"].max(),
            temp_data["video_id"].max()
        )+1
        MAX_SCORE = train_data["fraction_play_time"].max()

        test_data, calibration_data = train_test_split(temp_data, test_size=0.3, stratify=temp_data["is_hate"], random_state=run_id)
        del temp_data

        # Get max watch time
        max_watch_time_train = train_data.fraction_play_time.max()
        min_watch_time_train = train_data.fraction_play_time.min()
        
        # Rescale to not have negative values
        if args.score_model == "lightgcl":
            values_scores_ranker = []
            for user_id in predicted_harmfulness_scores.keys():
                for item_id in predicted_harmfulness_scores.get(user_id).keys():
                    values_scores_ranker.append(
                        predicted_harmfulness_scores.get(user_id)[item_id]
                    )            
            min_val = np.min(values_scores_ranker)

            for user_id in predicted_harmfulness_scores.keys():
                for item_id in predicted_harmfulness_scores.get(user_id).keys():
                    predicted_harmfulness_scores.get(user_id)[item_id] -= min_val

        # We consider repeated videos as coming from the training data
        # We drop those videos for which they are not seen twice.
        test_repeated_videos = train_data.dropna()
        test_repeated_videos = test_repeated_videos[(test_repeated_videos.is_hate == 0) & (test_repeated_videos.fraction_play_time > args.beta)]
        
        print("[*] REPEATED VIDEOS AVAILABLE: ", len(test_repeated_videos))
        print("[*] Num. harmful items on 2nd View: ", test_repeated_videos.is_hate_y.sum())

        print(f"Unique users: {num_users}")
        print(f"Max items: {num_items}")
        print(f"Max watch time: {MAX_SCORE}")

        print("[*] Training size: ", len(train_data))
        print("[*] Test size: ", len(test_data))
        print("[*] Calibration size: ", len(calibration_data))
        print("[*] Number of harmful video in test: ", test_data.is_hate.sum()) 
        
        # Given the training data, we compute the "global" score (e.g., the fraction of times a video was deemed harmful)
        tmp = train_data.groupby("video_id")["is_hate"].mean().reset_index()
        global_scores_items  = dict(zip(tmp["video_id"], tmp["is_hate"]))

        # Evaluate for all potential alphas
        for k in tqdm([20], desc=f"Run {run_id}"):

            # Consider only users with a number of items greater than k
            # both for safe, calibration and testing
            filtered_data = test_data[(test_data.groupby("user_id")["user_id"].transform("count") >= k)]
            filtered_calibration_data = calibration_data[(calibration_data.groupby("user_id")["user_id"].transform("count") >= k)]
            filtered_safe_data = test_repeated_videos

            # Obtain harm evaluations for each user in the test set and calibration set
            harmfulness_rating_test, _, ground_truth_test_harmfulness, _, _, _ = obtain_prediction_from_precomputed(
                filtered_data, precomputed_scores=predicted_harmfulness_scores
            )
            harmfulness_rating_test_calibration, _, ground_truth_calibration_harmfulness, user_ids_calibrations, item_ids_calibration, _ = obtain_prediction_from_precomputed(
                filtered_calibration_data, precomputed_scores=predicted_harmfulness_scores
            )

            del predicted_harmfulness_scores

            # Get the calibration scores from the ranker
            # These are needed to pick the best gamma for NAIVE
            naive_scores_calibration, _, _, _, _, _ = obtain_prediction_from_precomputed(
                filtered_calibration_data, precomputed_scores=predicted_watch_time
            )

            # Here, the pred ratings are the one we get from the prediction set
            pred_ratings_safe, _, _, user_ids_safe, item_ids_safe, _, feedback_second_time_watching, true_ratings_safe = obtain_prediction_from_precomputed(
                filtered_safe_data, precomputed_scores=predicted_watch_time, get_second_view=True
            )

            # Compute the harmfulness of the model on the full data for top-K
            pred_ratings, true_ratings, feedbacks, user_ids, item_ids, _ =  obtain_prediction_from_precomputed(
                filtered_data, precomputed_scores=predicted_watch_time
            )

            del predicted_watch_time

            # Re-gen the scores if we specify manually the ranker accuracy
            if args.accuracy_of_ranker != -1:
                harmfulness_rating_test = synthetic_classifier_predictions_random(
                    1-ground_truth_test_harmfulness, args.accuracy_of_ranker, 10000
                )
                harmfulness_rating_test_calibration = synthetic_classifier_predictions_random(
                    1-ground_truth_calibration_harmfulness, args.accuracy_of_ranker, 10000
                )

            # Create the naive and harmful aware scorers
            naive_scorer = NaiveScoreMethod(
                safe_user_ids=user_ids_safe,
                safe_items_scores=pred_ratings_safe,
                safe_items_scores_ground_truth=true_ratings_safe
            )
            harm_scorer = HarmScoreMethod(
                user_ids_safe,
                pred_ratings_safe,
                true_ratings_safe,
                user_ids,
                harmfulness_rating_test,
                user_ids_calibrations,
                harmfulness_rating_test_calibration,
            )

            # Generate the global harmfulness scores for both calibration and testing
            global_harmfulness_scores_calibration = np.array(
                [global_scores_items.get(item_id, 0) for item_id in item_ids_calibration]
            )
            global_harmfulness_scores_test = np.array(
                [global_scores_items.get(item_id, 0) for item_id in item_ids]
            )

            global_harm_scorer = HarmScoreMethod(
                user_ids_safe,
                pred_ratings_safe,
                true_ratings_safe,
                user_ids,
                1-global_harmfulness_scores_test,
                user_ids_calibrations,
                1-global_harmfulness_scores_calibration
            )

            # Split IDs for each CPU
            num_workers = min(args.cores, os.cpu_count())
            user_id_chunks = np.array_split(np.unique(user_ids), 
                                            num_workers
                                            )
            
            results_model_filtered = []
            with concurrent.futures.ProcessPoolExecutor(max_workers=num_workers) as executor:
                futures = list(
                    executor.submit(
                        process_user_only_model, chunk,
                        user_ids,
                        item_ids,
                        pred_ratings,
                        true_ratings,
                        feedbacks,
                        k) for chunk in user_id_chunks)

                for future in futures:
                    results_model_filtered.extend(future.result())
            
            size_of_recommendation, loss, ndcg_no_gamma, recall_no_gamma = zip(*results_model_filtered)
            size_of_recommendation_model = np.mean(size_of_recommendation)
            loss_model = np.mean(loss)
            ndcg_model = np.mean(ndcg_no_gamma)
            recall_model = np.mean(recall_no_gamma)
            del size_of_recommendation, loss, ndcg_no_gamma, recall_no_gamma # Remove variables to avoid using them again

            # We pick as base harm the current model
            base_harm = loss_model
            print("[**] Base harmfulness: ", base_harm)
            if args.dataset == "movielens":
                base_harm = args.base_harm

            # Find the best gamma based on the score
            if args.score_type == "globalharm":
                calibration_gammas_results = calibrate_gamma_precomputed(
                                            user_ids_calibrations,
                                            item_ids_calibration,
                                            global_harmfulness_scores_calibration,
                                            ground_truth_calibration_harmfulness,
                                            alpha=None, k=k,
                                            scoring_method=global_harm_scorer,
                                            max_score=1,
                                            cores=args.cores,
                                            method=args.method,
                                            device=DEVICE,
                                            num_gammas=100)
            elif args.score_type == "harm":
                calibration_gammas_results = calibrate_gamma_precomputed(
                                            user_ids_calibrations,
                                            item_ids_calibration,
                                            harmfulness_rating_test_calibration,
                                            ground_truth_calibration_harmfulness,
                                            alpha=None, k=k,
                                            scoring_method=harm_scorer,
                                            min_score=harmfulness_rating_test_calibration.min(),
                                            max_score=harmfulness_rating_test_calibration.max(),
                                            cores=args.cores,
                                            method=args.method,
                                            device=DEVICE,
                                            num_gammas=100)
            elif args.score_type == "naive":
                calibration_gammas_results = calibrate_gamma_precomputed(
                                        user_ids_calibrations,
                                        item_ids_calibration,
                                        naive_scores_calibration,
                                        ground_truth_calibration_harmfulness,
                                        alpha=None, k=k,
                                        scoring_method=naive_scorer,
                                        max_score=naive_scores_calibration.max(), # The max score is taken from the calibration
                                        cores=args.cores,
                                        method=args.method,
                                        device=DEVICE,
                                        num_gammas=100)

            # ------------------------------------------------------------------
            # [group_crc] Group-conditional (Mondrian) calibration.
            # Same Theorem-1 procedure (process_gammas, same 100-gamma grid,
            # same min/max as the global calibration) but restricted to the
            # calibration users of each group.
            # ------------------------------------------------------------------
            assert args.score_type == "harm", "group_crc only implemented for --score-type harm"
            calib_groups = np.array([group_of(u) for u in user_ids_calibrations])
            group_curves = {}
            n_calib_users = {"all": len(np.unique(user_ids_calibrations))}
            for g in ["hard", "easy"]:
                m = calib_groups == g
                n_calib_users[g] = len(np.unique(user_ids_calibrations[m]))
                print(f"[group_crc] calibration users in {g}: {n_calib_users[g]}")
                group_curves[g] = calibrate_gamma_precomputed(
                                            user_ids_calibrations[m],
                                            item_ids_calibration[m],
                                            harmfulness_rating_test_calibration[m],
                                            ground_truth_calibration_harmfulness[m],
                                            alpha=None, k=k,
                                            scoring_method=harm_scorer,
                                            min_score=harmfulness_rating_test_calibration.min(),
                                            max_score=harmfulness_rating_test_calibration.max(),
                                            cores=args.cores,
                                            method=args.method,
                                            device=DEVICE,
                                            num_gammas=100)
            group_curves["all"] = calibration_gammas_results
            for g, curve in group_curves.items():
                for gamma_c, score_c in curve:
                    calibration_curves_rows.append([run_id, args.method, g, n_calib_users[g], gamma_c, score_c])

            def pick_gamma(curve, alpha):
                # identical rule to the original code
                potential_gammas = [gamma for gamma, score in curve if score <= alpha]
                return min(potential_gammas) if len(potential_gammas) > 0 else curve[-1][0]

            test_users = np.unique(user_ids)
            test_groups = {u: group_of(u) for u in test_users}
            eval_groups = {
                "all": list(test_users),
                "hard": [u for u in test_users if u in hard_users_idx],          # same as --users hard
                "easy": [u for u in test_users if u in easy_users_idx],          # same as --users easy
                "other": [u for u in test_users if test_groups[u] == "other"],
            }
            print("[group_crc] test users per group:", {g: len(v) for g, v in eval_groups.items()})

            num_workers = min(args.cores, os.cpu_count())

            # Unfiltered model, per user
            base_per_user = {}
            with concurrent.futures.ProcessPoolExecutor(max_workers=num_workers) as executor:
                futures = [executor.submit(process_user_only_model_with_ids, chunk, user_ids, item_ids,
                                           pred_ratings, true_ratings, feedbacks, k)
                           for chunk in np.array_split(test_users, num_workers)]
                for f in futures:
                    for u, r in f.result():
                        base_per_user[u] = r

            alphas = np.linspace(0.0, base_harm, num=25)[::-1]

            # Which (gamma -> users) evaluations do we need?
            needed = {}
            assignment = {}  # (approach, alpha_idx) -> {user: gamma}
            for a_idx, alpha in enumerate(alphas):
                g_all = pick_gamma(group_curves["all"], alpha)
                g_grp = {"hard": pick_gamma(group_curves["hard"], alpha),
                         "easy": pick_gamma(group_curves["easy"], alpha),
                         "other": g_all}
                assignment[("global", a_idx)] = {u: g_all for u in test_users}
                assignment[("group", a_idx)] = {u: g_grp[test_groups[u]] for u in test_users}
                for appr in ["global", "group"]:
                    for u, gm in assignment[(appr, a_idx)].items():
                        needed.setdefault(gm, set()).add(u)

            print(f"[group_crc] distinct gammas to evaluate: {len(needed)}")
            per_user = {}  # (gamma, user) -> result tuple
            for gm, users in tqdm(sorted(needed.items()), desc="Eval gammas"):
                users = np.array(sorted(users))
                chunks = np.array_split(users, min(num_workers, len(users)))
                with concurrent.futures.ProcessPoolExecutor(max_workers=num_workers) as executor:
                    futures = [executor.submit(
                                process_user_with_ids,
                                chunk, user_ids, item_ids, pred_ratings, true_ratings, feedbacks,
                                k, harm_scorer, args.score_type, gm,
                                method=args.method,
                                second_time_feedback=feedback_second_time_watching,
                                safe_user_ids=user_ids_safe) for chunk in chunks]
                    for f in futures:
                        for u, r in f.result():
                            per_user[(gm, u)] = r

            for grp, users in eval_groups.items():
                if len(users) == 0:
                    continue
                size_b, loss_b, ndcg_b, rec_b = [np.mean([base_per_user[u][j] for u in users]) for j in range(4)]
                for appr in ["global", "group"]:
                    full_evaluation_results.append(
                        [run_id, args.method, appr, grp, len(users), -1, -1, np.nan, k, ndcg_b, loss_b, size_b, 0, rec_b, 0]
                    )
                for a_idx, alpha in enumerate(alphas):
                    for appr in ["global", "group"]:
                        asg = assignment[(appr, a_idx)]
                        res = [per_user[(asg[u], u)] for u in users]
                        size_s, loss_s, ndcg_s, repl_s, rec_s, used_s = [np.mean([r[j] for r in res]) for j in range(6)]
                        gammas_used = sorted(set(asg[u] for u in users))
                        full_evaluation_results.append(
                            [run_id, args.method, appr, grp, len(users), alpha, 1 - alpha / base_harm,
                             gammas_used[0] if len(gammas_used) == 1 else np.nan,
                             k, ndcg_s, loss_s, size_s, repl_s, rec_s, used_s]
                        )

        # Free some memory before running again
        del train_data

    df = pd.DataFrame(
        full_evaluation_results,
        columns=["run_id", "conformal_method", "approach", "group", "n_test_users", "alpha", "desired_reduction",
                 "gamma", "k", "nDCG @ k", "H(S,X)", "|S|", "random_items", "Recall @ k", "items_exhaustes"]
    )
    runs_str = "-".join(map(str, run_ids))
    df.to_csv(f"results_{args.tag}_{args.dataset}_{args.method}_{args.score_model}_{args.score_type}_runs{runs_str}_{args.beta}.csv", index=None)
    pd.DataFrame(calibration_curves_rows,
                 columns=["run_id", "conformal_method", "group", "n_calib_users", "gamma", "calib_bound"]
                 ).to_csv(f"calib_{args.tag}_{args.dataset}_{args.method}_{args.score_model}_runs{runs_str}_{args.beta}.csv", index=None)
