<div align="center">
  <img src="assets/the-apothecary-logo.png" alt="The Apothecary · 百草堂 logo" width="220" />

  <h1>The Apothecary · 百草堂</h1>

  <p>Prepare behaviour datasets and test what a model learns.</p>

  <p><a href="README_zh.md">中文</a> · <a href="https://mindaxis-ai.pages.dev/the-apothecary/">Website</a> · <a href="https://github.com/mindaxis-ai/the-apothecary">GitHub</a></p>
</div>

---

## Why The Apothecary

A model may follow a preference in one conversation and drop it as soon as the wording changes. The Apothecary explores whether examples, corrections, and preferences can teach a model to apply the same behaviour across different situations.

For example, a reviewer might prefer that a coding assistant ask for missing context before recommending a risky change. A small dataset can show when to ask, when to proceed, and what an unhelpful response looks like. Held-out examples let you compare the tuned model with the base model on situations neither encountered in that training run.

## What the project plans to do

- **Prepare behaviour datasets.** Collect examples, corrections, preferences, and counterexamples. Track provenance and keep evaluation examples separate from training data.
- **Run fine-tuning experiments.** Record the base model, dataset version, settings, and resulting model together.
- **Compare behaviour before and after training.** Run both models on the same held-out examples, inspect individual answers, and record regressions alongside improvements.

## First experiment

The assistant should ask one targeted question when a required detail is missing and deliver the answer when it has enough information. The repository includes 40 synthetic ChatML training examples in [train.jsonl](data/train.jsonl) and 12 separately authored prompts with review criteria in [eval.jsonl](data/eval.jsonl). The seed data is sized for a smoke test. Keep the evaluation prompts out of the training and validation sets.

### Train and deploy in Bailian

1. In the Beijing workspace, upload `data/train.jsonl` as a text SFT training dataset. Create a **Qwen3.8-27B** (`qwen3.8-27b`) task using **SFT · efficient training (LoRA)**. Use the console's automatic validation split. For a smoke test, start with 3 epochs and a batch size of 4 if the console accepts them. If the job requires more rows, add distinct examples to the seed and keep the held-out set fixed. [Training console guide](https://help.aliyun.com/zh/model-studio/model-training-on-console) · [Dataset rules](https://help.aliyun.com/zh/model-studio/text-generation-tuning-data-upload-rules)
2. Deploy the resulting checkpoint with **pay-by-token** billing. Copy the running deployment's **model code** and use an API key from that workspace. Record the dataset revision, settings, and training job ID alongside the evaluation. [Deployment guide](https://help.aliyun.com/zh/model-studio/model-deployment-token)
3. With Python 3.9+ and `DASHSCOPE_API_KEY` set in your local environment, run the comparison from this repository.

```sh
export DASHSCOPE_WORKSPACE_ID='<Beijing workspace ID>'
python3 evaluate.py --tuned-model '<running deployment model code>' --out runs/bailian.json
```

### Run the LM Studio baseline

Load [Qwen3-8B GGUF](https://huggingface.co/Qwen/Qwen3-8B-GGUF) in LM Studio and start its local server. Copy the identifier from `GET http://127.0.0.1:1234/v1/models`. If server authentication is enabled, set `LM_STUDIO_API_KEY` locally. Pass `--local-url` for a different server address. [LM Studio API](https://lmstudio.ai/docs/developer/openai-compat)

```sh
python3 evaluate.py --local-model qwen/qwen3-8b --out runs/local.json
```

Use both model flags in one command to record all three outputs together. Add `--limit 1` for a connection check. Bailian retains the fine-tuned weights for cloud inference. The local Qwen3-8B run checks the LM Studio path. Use the two cloud Qwen3.8-27B runs to measure the fine-tuning effect. [Bailian export FAQ](https://help.aliyun.com/zh/model-studio/model-training-on-console)

Review each answer against its `criterion` and fill in `passed` and `notes` in the report. Count correct answers for `ask` and `proceed` separately. In the cloud pair, a change from fail to pass is an improvement and pass to fail is a regression. Use a fresh output path to preserve existing ratings.

```sh
python3 -m unittest discover -s tests -v
```

## Related projects

[Alchemy Furnace](https://github.com/mindaxis-ai/alchemy-furnace) lets you compose and try agent behaviours in conversation. [The Archive](https://github.com/mindaxis-ai/the-archive) focuses on finding and citing local sources.
