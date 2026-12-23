# Speaker script, 10-minute version

For `slides/main.pdf` (17 slides and 11 appendix slides, 37 pages). Full version: `script_full.md` (not in the repository).

- **[click]** means go to the next PDF page.
- Length: 1310 words, about 11.3 minutes at 130 words per minute with 3 seconds per page change. Questions are not included.
- Running late? On slide 11 skip the sentence about the fifteen configurations, and on slide 15 name only the first and the last limit.
- For likely questions, see the end of `script_full.md`.

## Slide 1. Title

*PDF page 1 · about 0:25*

Hello everyone. My name is Nguyễn Hữu Phương. My topic is mitigating unwanted recommendations with statistical guarantees, using conformal risk control. It is based on a RecSys 2025 paper by Giovanni De Toni and his co-authors, and my slides are adapted from his talk.

## Slide 2. The Problem

*PDF pages 2–3 · about 0:35*

Recommender systems sometimes push harmful content. This report, for example, found that TikTok showed young users videos about eating disorders and self-harm. Platforms do give us a "Not interested" button, but many users don't know about it, or find that it changes very little.

**[click]** The author compares it to the button at a pedestrian crossing: you press it, and you're never sure that it did anything.

## Slide 3. The research question

*PDF page 4 · about 0:20*

So existing tools have low awareness, limited effect, and no theoretical guarantee. The question is: how can we *provably* reduce unwanted recommendations, using only *binary* feedback, where a user either reports a video or doesn't?

## Slide 4. What happens in real data

*PDF pages 5–6 · about 0:45*

The authors study KuaiRand, a dataset from Kuaishou, a Chinese platform similar to TikTok, with about twenty-seven thousand users. About 2.6 percent of videos were shown to someone who had already seen them. Each row shows the first and the second view: a green tick means not reported, a red cross means reported.

**[click]** Look at the last two rows. These videos had already been reported, but the platform showed them again. It's rare, about 0.1 percent of repeated views, but it happens.

## Slide 5. Recommender systems with risk control

*PDF pages 7–9 · about 0:45*

Let's start from a standard two-stage recommender. We give every item a score, keep the items above a threshold, lambda, then re-rank them and show the top k.

**[click]** The risk is the fraction of recommended items that the user flags. Here, two videos out of eight are flagged, so the risk is one quarter.

**[click]** So the technical question is: how do we choose lambda, so that the expected risk stays under a level alpha, while the recommendations stay as good as possible?

## Slide 6. Calibrating the threshold

*PDF pages 10–12 · about 0:45*

The answer is conformal risk control. We need only a score function and a calibration set, which is past data that we keep aside. This curve is an illustration. When lambda goes up, we filter more, so the risk goes down.

**[click]** The user chooses alpha, the red line. We take the lambda where the two lines cross, here 0.72.

**[click]** There is one important condition: the risk must decrease monotonically with lambda. Please remember it.

## Slide 7. The guarantee

*PDF page 13 · about 0:30*

Here is the formula. Lambda-hat is the smallest threshold whose measured risk, plus a small safety margin for the sample size, is still below alpha. Then, for any alpha, the expected risk for a new user is at most alpha. This needs new data to behave like the calibration data, and it holds *on average*, not for every single user.

## Slide 8. Why removing is not enough

*PDF pages 14–16 · about 0:35*

But filtering has a side effect. With lambda at 0.3, ten of these twenty items are left.

**[click]** At 0.5, there is only one. A very strict user would get an almost empty list.

**[click]** So the authors don't only *remove* risky items. They *replace* them with safe ones: videos that the user has already seen and probably liked.

## Slide 9. Main results

*PDF pages 17–18 · about 0:45*

Now the results, for four models and two strategies. On the left, the horizontal axis is the reduction the user asks for, and the vertical axis is the reduction they really get. The curves follow the ideal diagonal closely, so risk control works for both strategies.

**[click]** The difference is in the other two charts. For a hundred percent reduction, Remove returns an empty list, while Replace still returns about nine videos out of twenty. The ranking quality also falls more gently: nDCG ends at about 0.26 instead of zero.

## Slide 10. Limitations

*PDF page 19 · about 0:20*

The authors name four limitations. I will stress the last two: there is one threshold for everybody, and the guarantee holds only on average. My own experiments measure how much these two matter.

## Slide 11. My experiments (1): does the guarantee hold?

*PDF page 20 · about 0:55*

From here on, this is my own work. First, I re-ran fifteen of the authors' configurations. Twelve are identical, and the other three differ at a single level of alpha. So the results can be reproduced.

But matching the numbers does not mean the guarantee holds. I split the data again two hundred times and looked at the raw values. In the chart, a point above the dashed line means the risk is higher than alpha. With the original procedure, in red, Replace exceeds alpha at ten of twenty-four levels. The reason is that calibration ranks the videos in one order and the test uses another. With the same order in both steps, in blue, no level is exceeded. Splitting the data by user, as the theorem assumes, gives the same result.

I also tried Yambda, the Yandex Music listening dataset, which has a "dislike" button. There Replace does not keep the guarantee, because tracks people listen to again are still disliked.

So on KuaiRand the guarantee holds, once calibration meets the conditions.

## Slide 12. My experiments (2): what does it cost, and who pays?

*PDF page 21 · about 0:50*

The next question is what this guarantee costs, and who pays. Halving the risk cuts nDCG from 0.607 to 0.403, about one third. With Remove, the lists of ninety-nine percent of users change, while only 3.3 percent of users actually had a reported video.

In the chart, the dashed line is alpha. High-reporting users, the upper line, still face 2.8 times alpha. Low-reporting users are filtered although they were already below alpha.

The cause is the risk score. Its AUC is only 0.586, close to a random guess. In short, the filter knows neither who reports nor which video will be reported.

## Slide 13. My improvement: learn the risk score from the reports

*PDF page 22 · about 0:45*

So I tried one improvement: learn the risk score from the reports themselves. The paper uses the LightGCL score, which is not trained on the report labels.

On the left is the data: each interaction in the training set is an example, labelled by whether it was reported. In the middle is the model: gradient-boosted trees, small decision trees added one by one, each correcting the errors of the previous ones, to predict whether the user will report the video. The inputs are the report rate, the number of interactions and the watch ratio, for the user and for the video. On the right is the output: the probability of a report, with the sign flipped to give the risk score.

Only the risk score changes; the threshold, the filter and the guarantee stay the same, because conformal risk control works with any score.

## Slide 14. Results of the improvement

*PDF page 23 · about 0:40*

Here are the results. The green line is the boosted trees and the blue line is LightGCL. At the same fifty percent reduction, nDCG rises from 0.403 to 0.592, close to 0.607 without any filter. To avoid one report, the filter replaces thirty-five videos instead of three hundred and eleven. The risk of high-reporting users falls from 2.8 to 1.4 times alpha, and no level of alpha is exceeded. On Yambda, the music data, nDCG rises from 0.370 to 0.529.

## Slide 15. Limits of the improvement

*PDF page 24 · about 0:40*

But this improvement has three limits, one for each chart. First, when the conditions of the theorem are met, the filter is stricter for every score: the gain that comes with a guarantee is from 0.237 to 0.399, not from 0.403 to 0.592. Second, when the model learns from the past only, on Yambda about one third of the gain remains, and a simple count does as well. Third, the new score can be manipulated: when just 28 accounts, 0.5 percent, report the same video, it is filtered in sixty-six percent of its appearances for other users.

## Slide 16. Conclusion

*PDF page 25 · about 0:35*

To conclude, three points. The paper gives a filter placed after the recommender that needs only a yes-or-no signal and keeps the average risk below alpha. My experiments show that the guarantee holds when calibration meets the conditions, but the cost is high and unevenly shared. Boosted trees trained on the report labels remove most of that cost. What stays open is that the guarantee holds only on average, and that the new score can be manipulated when many accounts report together.

## Slide 17. Thank you

*PDF page 26 · about 0:10*

Thank you for listening. I'm happy to take your questions.

## Appendix (index and A1–A10)

*PDF pages 27–37 · not presented, open only if asked. Page 27 is the index of the appendix.*

- **A1 (page 28), reproduction:** table of 15 configurations; 12 are identical in threshold, risk and list size.
- **A2 (page 29), guarantee on KuaiRand:** original procedure, Replace exceeds alpha at 10 of 24 levels; with the same ranking or a split by user, 0 of 24; without the safety margin, 14 of 24.
- **A3 (page 30), Remove and Replace at 50% reduction:** the authors' nDCG and the recomputed nDCG for four models.
- **A4 (page 31), why the cost is high:** AUC and items filtered per avoided report; three of four models are not clearly better than a random score.
- **A5 (page 32), Yambda:** the dataset and the table of alpha levels exceeded. A list made only of re-listened tracks still has a risk of 0.527%, 3.6 times the smallest alpha, so Replace cannot keep the guarantee for music.
- **A6 (page 33), how the risk score is trained:** examples and labels, the shrunk rate formula (m = 100 for users, 20 for items), six features, five-part counting so a feature never contains its own label, boosted-tree settings.
- **A7 (page 34), improvement, quality and cost:** the product of two report rates, with no training, reaches nDCG 0.590 against 0.592 for boosted trees; with the theorem's conditions met, 0.399 against 0.237.
- **A8 (page 35), improvement by group:** high reporters go from 2.8 to 1.4 times alpha; on Yambda this group is filtered too much (5.9 tracks left).
- **A9 (page 36), split by time:** 0.404 to 0.457, against 0.370 to 0.529 with a random split; the guarantee holds at all 24 levels.
- **A10 (page 37), coordinated reports:** when 28 accounts (0.5%) report the same 100 videos, these are filtered in 65.9% of their appearances for other users, against 6.9%.