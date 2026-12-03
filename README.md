<div align="center">
  <img src="assets/the-apothecary-logo.png" alt="The Apothecary · 百草堂 logo" width="220" />

  <h1>The Apothecary · 百草堂</h1>

  <p>Prepare behaviour datasets and test what a model learns.</p>

  <p><a href="README_zh.md">中文</a> · <a href="https://github.com/mindaxis-ai/the-apothecary">GitHub</a></p>
</div>

---

## Why The Apothecary

A model may follow a preference in one conversation and drop it as soon as the wording changes. The Apothecary explores whether examples, corrections, and preferences can teach a model to apply the same behaviour across different situations.

For example, a reviewer might prefer that a coding assistant ask for missing context before recommending a risky change. A small dataset can show when to ask, when to proceed, and what an unhelpful response looks like. Held-out examples let you compare the tuned model with the base model on situations neither encountered in that training run.

## What the project plans to do

- **Prepare behaviour datasets.** Collect examples, corrections, preferences, and counterexamples. Track provenance and keep evaluation examples separate from training data.
- **Run local fine-tuning experiments.** Record the base model, dataset version, settings, and resulting adapter together.
- **Compare behaviour before and after training.** Run both models on the same held-out examples, inspect individual answers, and record regressions alongside improvements.

## Project status

The Apothecary is in planning. The first milestone is one target behaviour, one curated dataset, one local LoRA experiment, and one held-out comparison against the base model.

## Related projects

[Alchemy Furnace](https://github.com/mindaxis-ai/alchemy-furnace) lets you compose and try agent behaviours in conversation. [The Archive](https://github.com/mindaxis-ai/the-archive) focuses on finding and citing local sources.
