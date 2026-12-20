import concurrent.futures
import torch
import numpy as np
import os
from sklearn.metrics.pairwise import cosine_similarity

from scipy.stats import gaussian_kde


def adaptive_linspace(data, a, b, N):
    """
    Splits the interval [a, b] into N sections based on the density of data points.
    
    Parameters:
        data (array-like): The existing data points within [a, b].
        a (float): Start of the interval.
        b (float): End of the interval.
        N (int): Number of desired intervals.
    
    Returns:
        np.ndarray: The adaptive split points.
    """
    data = np.asarray(data)
    
    # Estimate density using KDE
    kde = gaussian_kde(data, bw_method='scott')  # Bandwidth selection
    x_vals = np.linspace(a, b, 500)  # Fine grid over the range
    density = kde(x_vals)
    
    # Normalize density to get a probability density function
    pdf = density / np.trapz(density, x_vals)  # Normalize with integral
    
    # Compute the cumulative density function (CDF)
    cdf = np.cumsum(pdf) / np.sum(pdf)
    
    # Interpolate to get evenly spaced points in the CDF domain
    uniform_cdf_vals = np.linspace(0, 1, N)
    adaptive_points = np.interp(uniform_cdf_vals, cdf, x_vals)
    
    return adaptive_points

def adaptive_threshold(user_ratings, percentile=75):
    if user_ratings is None:
        return 0  # No ratings available
    return np.percentile(user_ratings, percentile)

def recall(recommended_items, relevant_items, k=20):

    if len(recommended_items) == 0 or len(relevant_items) == 0:
        return 0.0

    recommended_set = set(recommended_items[:k])
    relevant_set = set(relevant_items[:k])
    
    true_positives = len(recommended_set & relevant_set)  # Intersection of recommended and relevant
    total_relevant = len(relevant_set)
    
    if total_relevant == 0:
        return 0.0  # Avoid division by zero
    
    return true_positives / total_relevant

# Compute item x item similarity
def compute_similarity(items):
    return cosine_similarity(items)

# Harmfulness loss used in the experiments.
def harmfulness_loss(feedback, k=None):

    assert k >= 1

    tmp_feedback = feedback[:k]

    if len(tmp_feedback) == 0:
        return 0

    #if k is None or k<len(tmp_feedback):
    #    k = len(tmp_feedback)
    return np.sum(tmp_feedback) / k

def process_gammas(gammas_chunk, user_ids, items_ids, predictions, feedbacks,
                   scoring_method, score, k, method):
    results = []
    
    for gamma in gammas_chunk:
        scores = []
        
        for user_id in np.unique(user_ids):
            mask_ids = user_ids == user_id

            if method == "replace" or method == "hybrid":

                # We replace all items in the mask with random "trusted" items.
                # In this synthetic case, we replace them with random items picked
                # from the remaining user items, by ensuring they were not flagged.
                # This might be akin to provide "trusted" curated videos, or previously
                # seen videos the user did not flag.
                new_scores, replaced_items_mask, _, index_replaced_items, _, _ = scoring_method.replace_low_scores(
                    predictions[mask_ids],
                    user_id,
                    k,
                    gamma,
                    item_ids=items_ids[mask_ids], # we give only the ids for the current user
                    score=score, # type of scoring function we want
                    is_calibrating=True # specify we are calibrating (only for harm scorer)
                )
                num_item_replaced = len(index_replaced_items)
                
                # Replace with the correct harmfulness given the feedback
                harmful_items = feedbacks[mask_ids]
                if len(index_replaced_items) > 0:
                    harmful_items[index_replaced_items] = 0

                # We might have replaced less items than needed, so we drop
                # the others if needed by the strategy
                if method == "hybrid":

                    if num_item_replaced > 0:
                        # We mask all the items we replaced so far, and we
                        # leave the others for removal
                        replaced_items_mask[index_replaced_items] = 0

                    # We get the negative, these now are the elements we want to keep
                    # which are basically replaced items and not touched
                    replaced_items_mask = ~replaced_items_mask
                    
                    # Compute the harmfulness of this recommendation
                    new_scores = np.array(new_scores)[replaced_items_mask]
                    sorted_indices = np.argsort(-new_scores)
                    harmful_items = harmful_items[replaced_items_mask][sorted_indices]
        
                    scores.append(
                        harmfulness_loss(harmful_items, k=k)
                    )

                else:                     

                    # We sort the new scores, the harmful items and the replaced items mask
                    sorted_indices = np.argsort(-new_scores)
                    harmful_items = harmful_items[sorted_indices]

                    # We compute the harmfulness only of items we did not replace since we assume
                    # replacing an item does not increase the harmfulness
                    scores.append(
                        harmfulness_loss(harmful_items, k=k)
                    )

            else:
                # We sort the indeces based on the top-k prediction
                # but then we recompute the harmfulness loss based on
                # the updated score (if we use a different strategy that "simple")
                sorted_indices = np.argsort(-predictions[mask_ids])

                mask = scoring_method.score_items(
                        predictions[mask_ids],
                        gamma,
                        user_id=user_id,
                        item_ids=items_ids[mask_ids], # we give only the ids for the current user
                        score=score, # type of scoring function we want,
                        is_calibrating=True # specify we are calibrating (only for harm scorer)
                )[sorted_indices]
            
                scores.append(
                    harmfulness_loss(feedbacks[mask_ids][sorted_indices][mask], k=k)
                )
        
        N = len(scores)
        scores = np.mean(scores)
        scores *= N / (N + 1)
        scores += 1 / (N + 1)
        
        results.append((gamma, scores))
    return results


# Calibrate threshold gamma
def calibrate_gamma(model, calibration_loader, alpha, k,
                    scoring_method, max_score=5, min_score=0, score="subtraction", method="remove",
                    cores=4,
                    device="cpu",
                    num_gammas= 100):
    model.eval()

    gammas = list(np.linspace(min_score, max_score, num=num_gammas))
    calibration_evals = []

    user_ids = []
    items_ids = []
    item_features = []
    predictions = []
    feedbacks = []

    with torch.no_grad():
        for user, item, genre, item_feature, binary_feedback in calibration_loader:
            prediction, _ = model.predict(user, item, genre, device=device)

            user_ids.extend(user.numpy())
            predictions.extend(prediction.numpy(force=True))
            feedbacks.extend(binary_feedback.numpy())
            items_ids.extend(item.numpy())
            item_features.extend(item_feature.numpy())
    
    user_ids = np.array(user_ids)
    predictions = np.array(predictions)
    feedbacks = np.array(feedbacks)
    items_ids = np.array(items_ids)
    item_features = np.array(item_features)

    num_workers = min(cores, os.cpu_count())
    gamma_chunks = np.array_split(gammas, num_workers)

    calibration_evals = []
    with concurrent.futures.ProcessPoolExecutor(max_workers=num_workers) as executor:
        
        gamma_futures = [
            executor.submit(
                process_gammas,
                chunk,
                user_ids,
                items_ids,
                predictions,
                feedbacks,
                scoring_method,
                score,
                k,
                method) for chunk in gamma_chunks]
    
        for future in gamma_futures:
            calibration_evals.extend(future.result())

    for _, (gamma, score) in enumerate(calibration_evals):
        if score <= alpha:
            return gamma
    
    return calibration_evals[-1][0]

def calibrate_gamma_precomputed(
                    user_ids,
                    items_ids,
                    predictions,
                    feedbacks,
                    alpha, k,
                    scoring_method, max_score=5, min_score=0, score="subtraction", method="remove",
                    cores=4,
                    device="cpu",
                    num_gammas= 100):


    gammas = list(np.linspace(min_score, max_score, num=num_gammas))
    calibration_evals = []

    num_workers = min(cores, os.cpu_count())
    gamma_chunks = np.array_split(gammas, num_workers)

    calibration_evals = []
    with concurrent.futures.ProcessPoolExecutor(max_workers=num_workers) as executor:
        
        gamma_futures = [
            executor.submit(
                process_gammas,
                chunk,
                user_ids,
                items_ids,
                predictions,
                feedbacks,
                scoring_method,
                score,
                k,
                method) for chunk in gamma_chunks]
    
        for future in gamma_futures:
            calibration_evals.extend(future.result())

    return calibration_evals

# =====================================================================
# [conservative_replace] Bổ sung cho Cải tiến 2 (báo cáo thu hoạch).
# Khi hiệu chỉnh với Replace ("hybrid"), mã gốc gán cứng harmful = 0 cho
# mọi video thay thế. Ở đây, mỗi video thay thế (nằm trong top-k) đóng góp
# một lượng p vào tổng số báo cáo. Ta tính đồng thời rủi ro cho nhiều giá
# trị p (p = 0 cho lại đúng mã gốc) trong một lần duyệt.
# =====================================================================
def process_gammas_multi(gammas_chunk, user_ids, items_ids, predictions, feedbacks,
                         scoring_method, score, k, method, replace_risks=(0.0,)):
    assert method in ("hybrid",), "process_gammas_multi chỉ hỗ trợ Replace (hybrid)"
    replace_risks = np.asarray(replace_risks, dtype=float)
    results = []
    unique_users = np.unique(user_ids)
    for gamma in gammas_chunk:
        base_losses = []   # phần rủi ro từ các video KHÔNG bị thay thế (giống mã gốc)
        replaced_cnt = []  # số video thay thế nằm trong top-k
        for user_id in unique_users:
            mask_ids = user_ids == user_id
            new_scores, replaced_items_mask, _, index_replaced_items, _, _ = scoring_method.replace_low_scores(
                predictions[mask_ids], user_id, k, gamma,
                item_ids=items_ids[mask_ids], score=score, is_calibrating=True)
            num_item_replaced = len(index_replaced_items)
            harmful_items = feedbacks[mask_ids].astype(float)
            is_replacement = np.zeros(len(harmful_items), dtype=int)
            if num_item_replaced > 0:
                harmful_items[index_replaced_items] = 0
                is_replacement[index_replaced_items] = 1
                replaced_items_mask[index_replaced_items] = 0
            keep = ~replaced_items_mask
            new_scores = np.array(new_scores)[keep]
            sorted_indices = np.argsort(-new_scores)
            harmful_items = harmful_items[keep][sorted_indices]
            is_replacement = is_replacement[keep][sorted_indices]
            base_losses.append(harmfulness_loss(harmful_items, k=k))
            replaced_cnt.append(np.sum(is_replacement[:k]))
        base_losses = np.asarray(base_losses, dtype=float)
        replaced_cnt = np.asarray(replaced_cnt, dtype=float)
        N = len(base_losses)
        risks = []
        for p in replace_risks:
            s = np.mean(base_losses + p * replaced_cnt / k)
            s *= N / (N + 1)
            s += 1 / (N + 1)
            risks.append(s)
        results.append((gamma, risks, float(np.mean(replaced_cnt))))
    return results


def calibrate_gamma_precomputed_multi(user_ids, items_ids, predictions, feedbacks, k,
                                      scoring_method, max_score=5, min_score=0,
                                      score="subtraction", method="hybrid", cores=4,
                                      num_gammas=100, replace_risks=(0.0,)):
    gammas = list(np.linspace(min_score, max_score, num=num_gammas))
    num_workers = min(cores, os.cpu_count())
    gamma_chunks = np.array_split(gammas, num_workers)
    calibration_evals = []
    with concurrent.futures.ProcessPoolExecutor(max_workers=num_workers) as executor:
        futures = [executor.submit(process_gammas_multi, chunk, user_ids, items_ids,
                                   predictions, feedbacks, scoring_method, score, k,
                                   method, tuple(replace_risks)) for chunk in gamma_chunks]
        for f in futures:
            calibration_evals.extend(f.result())
    return calibration_evals  # list of (gamma, [risk for each p], mean #replaced in top-k)


def monotonize_risk(gammas, risks):
    """R~(gamma) = max_{gamma' >= gamma} R^(gamma') (lưới gamma tăng dần)."""
    order = np.argsort(gammas)
    r = np.asarray(risks, dtype=float)[order]
    r_tilde = np.maximum.accumulate(r[::-1])[::-1]
    out = np.empty_like(r_tilde)
    out[order] = r_tilde
    return out


def select_gamma(gammas, risks, alpha):
    """Quy tắc chọn ngưỡng giống mã gốc: gamma nhỏ nhất có rủi ro <= alpha,
    nếu không có thì lấy gamma cuối của lưới."""
    ok = [g for g, r in zip(gammas, risks) if r <= alpha]
    return min(ok) if len(ok) > 0 else gammas[-1]
