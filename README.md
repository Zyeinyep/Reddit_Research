# AI and Online Scams

An ongoing research project with Prof. Arjun Arunasalam at Florida International University. We study how Reddit users describe AI's role in online scams, including suspected uses of voice cloning and deepfakes and how users use AI to assess suspicious content.

## Research approach

We collected over 100,000 posts from scam-related subreddits using Project Arctic Shift. We combined keyword filtering with machine learning to identify discussions relevant to both AI and scams. I curated a sample of 500 posts and independently labeled 250 for relevance.

We compared five classification approaches, including TF-IDF with logistic regression, DistilBERT, RoBERTa, and BART. We prioritized recall because missing relevant posts during screening could leave important themes out of the qualitative analysis. We selected RoBERTa to screen the larger dataset and are now reviewing flagged posts and refining our qualitative codebook.

## Repository contents

- [DistilBERT training notebook](DistilBERT_FineTuning_Training.ipynb) — Documents the fine-tuning workflow for one of the relevance classifiers evaluated in the study.

## Status

Qualitative analysis is ongoing. We are targeting the 2027 Human–AI Interaction Conference (HAIC) for submission.
