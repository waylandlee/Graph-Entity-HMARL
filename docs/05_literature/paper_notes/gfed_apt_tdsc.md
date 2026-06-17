# GFED/APT TDSC 稿件笔记

## 核心思想

该论文将云环境 APT 防御建模为两层博弈：

- 外层：攻击者与防御者之间的资源竞争。
- 内层：防御者之间由资源投入意愿差异引发的偏好竞争。

## 对本项目的启发

- 不应把所有蓝方防御者视为完全同质。
- 可将 willingness 转化为 CAGE4 中的 mission-aware / zone-aware preference。
- 可采用共享表示层与个性化决策头。
- 可增加偏好权重和攻击强度相关的敏感性实验。

## 不宜直接照搬的部分

- 不应直接在 CAGE4 中使用 Colonel Blotto 资源胜负规则。
- 除非技术上确有必要，不应强行引入 federated learning。

