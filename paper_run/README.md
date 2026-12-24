# 论文模型复现

在项目根目录使用 Python 3.12.3 和 RTX 4090 运行。依赖见 requirements.txt。原始数据保留在上一级，未打包。

## 直接推理

在 paper_run 目录执行 python predict.py 可复核两组指标。在该目录的 Python 会话使用以下代码，其中 df 为使用原数据列名、单位和编码的 DataFrame。

```python
from predict import predict
result = predict(df)
```

probability 是 XGBoost 的类别 1 概率，未另做校准。prediction 以 ≥ 0.57 分类。inference_pipeline.joblib 是原 reproduced_pipeline.joblib 重新绑定自定义类模块后保存的推理副本，配套 reproduced_best_model.joblib、selected_features.json 和 reproduce_best_model0.py。CPU 加载已验证。仅用于研究。

## 复现记录

在独立空目录放入本目录两个原始脚本、selected_features.json，以及根目录的 train_split.csv、test_split.csv、processed_with_features_LEFT_JOIN_all_rows.csv、External Verification00.csv。依次运行 python reproduce_best_model0.py 和 python risk_stratification.py。避免在已有模型目录训练以免覆盖。结果见 run.log 与 strata.log。

表 2 的 CV 使用开发集整体拟合的预处理和固定特征，交叉验证使用分类器默认分类规则。留出和外部分类使用固定 0.57。未重新搜索特征、超参数或阈值。图 3C 使用独立脚本，按开发集折外概率中位数分组，最终训练显式设置 random_state=42，与主脚本不同。不要混用两种分组。
