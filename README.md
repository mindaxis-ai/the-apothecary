# The Apothecary

Prepare behaviour datasets, fine-tune local models, and verify what they learned.

The Apothecary is a planned [MindAxis AI](https://github.com/mindaxis-ai) tool for answering a practical question after a fine-tuning run: did the model learn the intended behaviour, and which examples show it?

## Status

Planning. This repository contains the project brief. There is no runnable application or training workflow yet.

## Proposed workflow

1. **Prepare examples.** Describe the behaviour with input and expected response pairs. Track where the examples came from and keep evaluation examples separate from training data.
2. **Fine-tune locally.** Record the base model, dataset version, and training settings alongside each run.
3. **Compare before and after.** Run the same held-out examples against the base and tuned models. Inspect individual outputs alongside aggregate results so regressions are visible.

The first milestone is one reproducible run using a small dataset, one local base model, and a saved before-and-after evaluation. Dataset format and training backend will be decided as part of that milestone.

## Related projects

- [Alchemy Furnace](https://github.com/mindaxis-ai/alchemy-furnace) — compose, run, and observe reusable AI Skills.
- [The Archive](https://github.com/mindaxis-ai/the-archive) — consult local knowledge with visible sources and citations.
