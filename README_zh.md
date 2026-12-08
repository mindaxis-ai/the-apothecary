<div align="center">
  <img src="assets/the-apothecary-logo.png" alt="百草堂 · The Apothecary logo" width="220" />

  <h1>百草堂 · The Apothecary</h1>

  <p>整理行为训练数据，检验模型学到了什么。</p>

  <p><a href="README.md">English</a> · <a href="https://mindaxis-ai.pages.dev/the-apothecary/">官网</a> · <a href="https://github.com/mindaxis-ai/the-apothecary">GitHub</a></p>
</div>

---

## 为什么做百草堂

模型可能在一次对话里遵循你的偏好，换个问法却表现不同。百草堂想验证的是，用示例、纠正和偏好做微调，能否让模型在不同场景里更稳定地表现出同一种行为。

拿代码审查来说，你希望助手遇到风险较高、上下文又不足的改动时，先问一句。可以准备一些例子，说明何时该问、何时可以继续、哪些回应会误导人。再留出一组未参与训练的例子，用同样的输入比较基础模型与微调后的模型。

## 计划做什么

- **整理行为数据。** 收集示例、纠正、偏好和反例，记录来源，并把评测样本和训练样本分开。
- **记录微调实验。** 把基础模型、数据版本、训练设置和生成的模型放在同一份实验记录里。
- **对比训练前后的行为。** 用同一组留出样本测试两个模型，逐条查看答案，记录改进和退步。

## 首轮实验

当完成任务所需的信息缺失时，助手问一个具体问题。信息充分时，直接给出结果。仓库提供 [40 条合成 ChatML 训练样例](data/train.jsonl) 和 [12 道单独编写的留出题](data/eval.jsonl)。训练数据用于小规模试跑。留出题只用于评测。

### 在百炼训练和部署

1. 在华北 2（北京）业务空间上传 `data/train.jsonl`，选择文本 SFT 数据集。用 **Qwen3.8-27B**（`qwen3.8-27b`）创建 **SFT · 高效训练（LoRA）** 任务，并让控制台自动拆分验证集。若控制台允许，初次试跑可用 3 轮、批大小 4。若提示数据量不足，补充不同的训练样例，保留原有留出集。[百炼训练指南](https://help.aliyun.com/zh/model-studio/model-training-on-console) · [数据上传规则](https://help.aliyun.com/zh/model-studio/text-generation-tuning-data-upload-rules)
2. 选用 **Token 按量部署**，待服务运行后复制部署的 **模型 Code**，并使用同一业务空间的 API Key。记录训练的数据版本、任务 ID 和超参数，便于复查。[按量部署指南](https://help.aliyun.com/zh/model-studio/model-deployment-token)
3. 在有 Python 3.9+ 的本机环境中设置 `DASHSCOPE_API_KEY`，进入仓库运行以下命令。

```sh
export DASHSCOPE_WORKSPACE_ID='<北京业务空间 ID>'
python3 evaluate.py --tuned-model '<部署后的模型 Code>' --out runs/bailian.json
```

### 在 LM Studio 试跑本地基线

加载 [Qwen3-8B GGUF](https://huggingface.co/Qwen/Qwen3-8B-GGUF) 并启动 LM Studio 本地服务。在 `GET http://127.0.0.1:1234/v1/models` 的响应中查找模型 ID。若本地服务开启认证，在本机设置 `LM_STUDIO_API_KEY`。服务地址不同时用 `--local-url` 指定。[LM Studio API](https://lmstudio.ai/docs/developer/openai-compat)

```sh
python3 evaluate.py --local-model qwen/qwen3-8b --out runs/local.json
```

同一条命令可同时传入两个模型参数，将三组回答保存到一份报告。加 `--limit 1` 可先验证连通性。百炼微调权重留在云端。本地 Qwen3-8B 用于验证 LM Studio 推理链路。微调效果以两组云端 Qwen3.8-27B 的对比为准。[百炼模型导出说明](https://help.aliyun.com/zh/model-studio/model-training-on-console)

依据每道题的 `criterion` 检查答案，填写报告里的 `passed` 和 `notes`。分别统计 `ask`（该追问）和 `proceed`（该继续）的通过数。对同一道题，云端基础模型未通过而微调模型通过，记为改进，反过来则记为退步。重复跑分时使用新的输出路径，以保留之前的人工判断。

```sh
python3 -m unittest discover -s tests -v
```

## 相关项目

[炼丹炉](https://github.com/mindaxis-ai/alchemy-furnace)可以配置 AI 角色并在对话中试用其能力。[藏经阁](https://github.com/mindaxis-ai/the-archive)关注本地资料的检索与引用。
