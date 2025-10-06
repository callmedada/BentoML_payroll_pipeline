# Payroll Periodicity Bento Service

## 使用 uv 安装与运行、

```bash
、brew install uv

uv venv
source .venv/bin/activate

# 同步依赖
uv sync
```

## 配置 LangExtract API Key

```bash
export LANGEXTRACT_API_KEY="<your-api-key>"
```

## 开发运行

```bash
uv run bentoml serve --reload
```

## 调用示例

```bash
curl -s http://127.0.0.1:3000/analyze \
  -H 'Content-Type: application/json' \
  -d '{
    "transactions": [
      {"timestamp": "2025-10-06T12:00:00Z", "amount": -3500.0, "description": "ACME PAYROLL 2025-10-06"},
      {"timestamp": "2025-09-21T12:00:00Z", "amount": -3500.0, "description": "ACME PAYROLL 2025-09-21"},
      {"timestamp": "2025-09-07T12:00:00Z", "amount": -3500.0, "description": "ACME PAYROLL 2025-09-07"}
    ]
  }'
```

## 打包并运行 Bento

```bash
bentoml build
bentoml serve payroll_periodicity:latest
```

## 说明
- 顺序：先 LangExtract 提取对手方 → 并行计算 Lomb–Scargle、Rayleigh、间隔众数 → 融合 → business rule 占位 → 输出。