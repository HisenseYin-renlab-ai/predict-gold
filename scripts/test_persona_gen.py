#!/usr/bin/env python3
"""
Quick demo: generate ONE sample persona via Volcano ARK to verify the LLM pipeline works.

Run: python3 scripts/test_persona_gen.py
"""
import json
import os
import sys
import time
import urllib.request
from pathlib import Path


def load_env() -> dict[str, str]:
    env_path = Path(__file__).parent.parent / ".env"
    if not env_path.exists():
        sys.exit(f"ERROR: {env_path} not found")
    out = {}
    for line in env_path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def generate_persona(
    api_key: str,
    base_url: str,
    model: str,
    tier: int,
    subtype: str,
    constraints: str,
) -> tuple[str, dict]:
    system = """你是金价行为模拟系统的角色生成器。

任务：为指定的 tier+subtype 生成一个真实可信的市场参与者 persona。

输出严格的 JSON（无 markdown 代码块，直接 JSON），字段：
{
  "name": "真实姓名（按国家文化）",
  "age": int,
  "gender": "male|female",
  "country": "国家",
  "city": "城市",
  "occupation": "具体职业",
  "education": "教育背景",
  "capital_usd": int,
  "info_diet": [
    {"channel": "信道ID", "when": "时段", "weight": 0-1}
  ],
  "risk_profile": "conservative|moderate|aggressive",
  "herd_susceptibility": 0-1,
  "bias_signed": -1 to 1,
  "decision_style": "1-2 句话描述",
  "life_event": "100-200 字真实生活切片，包含最近的具体经历、心理状态、为什么会用这种方式投资",
  "voice_sample": "他/她最近可能在群里说的一句话（用本地语气）"
}

要求：
- 必须有具体名字（用真实国家姓名表），不能是"小明#1"
- 资金量必须符合身份（互联网员工 $10k-30k，退休工人 $50k-200k，对冲基金 PM $500M+）
- life_event 必须有"为什么是他"，不能笼统说"喜欢炒股"
- voice_sample 必须接地气，符合人物语气和文化背景"""

    user = f"生成 Tier {tier} - {subtype} 的一个 persona。约束：{constraints}"

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "temperature": 0.9,
        "max_tokens": 1200,
    }

    req = urllib.request.Request(
        f"{base_url}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
    )
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=60) as resp:
        body = json.loads(resp.read())
    elapsed = time.perf_counter() - t0
    return body["choices"][0]["message"]["content"], {"elapsed_s": elapsed, "usage": body.get("usage", {})}


def main():
    env = load_env()
    api_key = env.get("ARK_API_KEY")
    base = env.get("ARK_BASE_URL", "https://ark.cn-beijing.volces.com/api/v3")
    model = env.get("ARK_MODEL_PRO", "doubao-1-5-pro-32k-250115")
    if not api_key:
        sys.exit("ERROR: ARK_API_KEY missing in .env")

    print(f"Provider : Volcano ARK  ({base})")
    print(f"Model    : {model}")
    print("─" * 70)

    # Generate 3 diverse samples — different tier + subtype each — to show variety.
    samples = [
        (5, "FOMO 散户", "30 岁左右男性，美国，资金 $5K-30K，TikTok/Reddit 主要信息源"),
        (5, "中国大妈", "55-65 岁女性，中国二三线城市，资金 ¥500K-2M，微信群是主要信息源"),
        (4, "中文财经 KOL（非顶流，腰部）", "微博/雪球 10-50万粉，立场不极端，技术分析为主"),
    ]

    for tier, subtype, constraints in samples:
        print(f"\n▼ Tier {tier} — {subtype}\n")
        content, meta = generate_persona(api_key, base, model, tier, subtype, constraints)
        # Try to pretty-print if it's valid JSON
        try:
            data = json.loads(content)
            print(json.dumps(data, indent=2, ensure_ascii=False))
        except json.JSONDecodeError:
            print(content)
        print(f"\n  ⏱  {meta['elapsed_s']:.2f}s  ·  tokens: {meta['usage']}")
        print("─" * 70)

    print("\n✅ All 3 personas generated.  LLM pipeline confirmed.")


if __name__ == "__main__":
    main()
