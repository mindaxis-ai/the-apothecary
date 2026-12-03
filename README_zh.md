<div align="center">
  <img src="assets/the-apothecary-logo.png" alt="百草堂 · The Apothecary logo" width="220" />

  <h1>百草堂 · The Apothecary</h1>

  <p>整理行为训练数据，检验模型学到了什么。</p>

  <p><a href="README.md">English</a> · <a href="https://github.com/mindaxis-ai/the-apothecary">GitHub</a></p>
</div>

---

## 为什么做百草堂

模型可能在一次对话里遵循你的偏好，换个问法却表现不同。百草堂想验证的是，用示例、纠正和偏好做微调，能否让模型在不同场景里更稳定地表现出同一种行为。

拿代码审查来说，你希望助手遇到风险较高、上下文又不足的改动时，先问一句。可以准备一些例子，说明何时该问、何时可以继续、哪些回应会误导人。再留出一组未参与训练的例子，用同样的输入比较基础模型与微调后的模型。

## 计划做什么

- **整理行为数据。** 收集示例、纠正、偏好和反例，记录来源，并把评测样本和训练样本分开。
- **记录本地微调实验。** 把基础模型、数据版本、训练设置和生成的适配器放在同一份实验记录里。
- **对比训练前后的行为。** 用同一组留出样本测试两个模型，逐条查看答案，记录改进和退步。

## 项目状态

百草堂处于规划阶段。第一个里程碑聚焦一种行为、一份整理过的数据集、一次本地 LoRA 微调，以及一轮与基础模型的留出集对比。

## 相关项目

[炼丹炉](https://github.com/mindaxis-ai/alchemy-furnace)可以配置 AI 角色并在对话中试用其能力。[藏经阁](https://github.com/mindaxis-ai/the-archive)关注本地资料的检索与引用。
