# 技术架构文档（Architecture）

> **配套文档**：[ECOSYSTEM.md](./ECOSYSTEM.md)（生态地图圣经，定义 2000 个 agent 与关系）
>
> 本文件聚焦"**怎么实现**"：技术栈、核心组件、并发架构、前端、数据流、实施路线。

---

## 目录

1. [系统总览](#1-系统总览)
2. [技术栈](#2-技术栈)
3. [核心组件](#3-核心组件)
4. [LLM Provider 抽象（关键）](#4-llm-provider-抽象关键)
5. [并发架构](#5-并发架构)
6. [前端架构](#6-前端架构)
7. [数据模型与持久化](#7-数据模型与持久化)
8. [Repo 结构](#8-repo-结构)
9. [实施路线（Roadmap）](#9-实施路线roadmap)
10. [运维与部署](#10-运维与部署)

---

## 1. 系统总览

```
┌─────────────────────────────────────────────────────────────────────┐
│                          浏览器（Next.js 前端）                       │
│   - 主视图：价格曲线 + 订单流 + agent 面板                            │
│   - 信息扩散动画 / 内心戏面板 / 事件触发面板                          │
└─────────────────────────────────────────────────────────────────────┘
                              ▲
                       WebSocket / REST
                              ▼
┌─────────────────────────────────────────────────────────────────────┐
│                        FastAPI 后端                                  │
│   ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐     │
│   │  Simulation      │  │  Order Book /   │  │  Event Bus /     │     │
│   │  Engine          │  │  Matching       │  │  Information     │     │
│   │  (tick loop)     │  │  Engine         │  │  Channels        │     │
│   └────────┬────────┘  └────────┬────────┘  └────────┬────────┘     │
│            │                    │                    │               │
│            ▼                    ▼                    ▼               │
│   ┌─────────────────────────────────────────────────────────┐       │
│   │            Agent Runtime（管理 2000 个 agent）           │       │
│   │   - 触发器检查、并发调度、状态管理                       │       │
│   └─────────────────────────┬───────────────────────────────┘       │
│                             │                                       │
│                             ▼                                       │
│   ┌─────────────────────────────────────────────────────────┐       │
│   │           LLM Provider 抽象层（关键设计）                │       │
│   │   - ClaudeCliProvider  (claude -p, 并发 ~5)              │       │
│   │   - AnthropicApiProvider (单 key, 并发 ~50)              │       │
│   │   - KeyPoolProvider (50 keys × 40 = 2000)                │       │
│   └─────────────────────────────────────────────────────────┘       │
│                             │                                       │
│                             ▼                                       │
│   ┌─────────────────────────────────────────────────────────┐       │
│   │          State Store（SQLite/Postgres + Redis）          │       │
│   └─────────────────────────────────────────────────────────┘       │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 2. 技术栈

### 后端
| 组件 | 选型 | 理由 |
|---|---|---|
| 语言 | Python 3.12 | LLM 调用生态成熟，asyncio 强大 |
| 框架 | FastAPI | 异步原生，WebSocket 支持好 |
| 异步运行时 | asyncio + uvloop | 高并发刚需 |
| LLM 调用 | 自研抽象层 | 三种 provider 可切换 |
| 撮合引擎 | 纯 Python（自写） | 控制权完整，业务复杂 |
| 消息总线 | asyncio.Queue + Redis pub/sub | Dev 内存版，Prod Redis |
| 持久化 | SQLite (Dev) / Postgres (Prod) | 模拟历史、agent 状态 |
| 缓存 | Redis | LLM 响应缓存、热点 agent 状态 |

### 前端
| 组件 | 选型 | 理由 |
|---|---|---|
| 框架 | Next.js 14 (App Router) | 服务端渲染 + 客户端水合 |
| UI | Tailwind + shadcn/ui | 美观，符合用户偏好 |
| 图表 | ECharts | 复杂金融图表友好 |
| 实时通信 | WebSocket | 实时推送 |
| 状态管理 | Zustand | 简单 |
| 动画 | Framer Motion | 信息扩散动画 |

### 部署
| 组件 | 选型 |
|---|---|
| 容器化 | Docker + docker-compose |
| 编排（Prod） | 单机 docker compose 或 k8s |
| CI | GitHub Actions |
| 监控 | Prometheus + Grafana（可选） |

---

## 3. 核心组件

### 3.1 Simulation Engine

`backend/sim/engine.py`

```python
class SimulationEngine:
    """
    主循环：每个 tick 执行 5 步
    """
    def __init__(self, config: SimConfig):
        self.tick = 0
        self.current_time = config.start_time
        self.tick_ms_real = config.tick_ms_real  # wall-clock tick 间隔
        self.tick_minutes_sim = 1  # 1 tick = 1 分钟模拟时间
        
        self.event_world = EventWorld(...)
        self.info_bus = InformationBus(...)
        self.order_book = OrderBook(...)
        self.agent_runtime = AgentRuntime(...)
        self.llm_provider = build_llm_provider(config.llm_mode)
        
    async def run_tick(self):
        # Step 1: 事件世界推进
        new_events = await self.event_world.advance(self.current_time)
        
        # Step 2: 信息扩散
        for ev in new_events:
            await self.info_bus.publish_event(ev)
        await self.info_bus.advance_tick()  # 处理延迟队列
        
        # Step 3: Agent 决策（并发）
        triggered_agents = self.agent_runtime.get_triggered(self.current_time)
        decisions = await self.agent_runtime.run_decisions_concurrent(
            triggered_agents, self.llm_provider
        )
        
        # Step 4: 撮合
        orders = [d.order for d in decisions if d.order]
        trades = self.order_book.match_orders(orders)
        for d in decisions:
            if d.speak:
                await self.info_bus.publish_speak(d.speak, agent=d.agent_id)
        
        # Step 5: 反身性回流
        new_price = self.order_book.last_price()
        await self.info_bus.publish_price_signal(new_price)
        
        # 推送到前端
        await self.broadcast_tick_state()
        
        self.tick += 1
        self.current_time += timedelta(minutes=self.tick_minutes_sim)
        
    async def run(self):
        while self.tick < self.config.max_ticks:
            await self.run_tick()
            await asyncio.sleep(self.tick_ms_real / 1000)
```

### 3.2 Order Book / Matching Engine

`backend/market/order_book.py`

**数据结构**：
```python
@dataclass
class Order:
    order_id: str
    agent_id: str
    side: Literal["buy", "sell"]
    order_type: Literal["limit", "market", "algo"]
    size_oz: float
    limit_price: float | None  # None for market
    algo_strategy: str | None  # VWAP/TWAP/Iceberg
    timestamp: datetime
    
class OrderBook:
    """
    买卖盘 + 撮合
    """
    def __init__(self):
        self.bids: SortedDict[float, list[Order]] = SortedDict()  # 按价格降序
        self.asks: SortedDict[float, list[Order]] = SortedDict()  # 按价格升序
        self.last_price: float = 2000.0  # 初始金价
        self.trade_log: list[Trade] = []
        
    def match_orders(self, orders: list[Order]) -> list[Trade]:
        # 1. 限价单挂上盘
        # 2. 市价单立即吃单
        # 3. 算法单按策略拆分
        # 4. 价格优先 + 时间优先撮合
        ...
        
    def best_bid_ask(self) -> tuple[float, float]:
        ...
```

**性能考虑**：
- 2000 个 agent 每 tick 最多 ~300 个下单
- 撮合 O(log n) 用 SortedDict
- 单次 tick 撮合 < 10ms

### 3.3 Event Bus / Information Channels

`backend/events/info_bus.py`

```python
class InformationBus:
    """
    信息总线 + 信道路由
    """
    def __init__(self, channels_config: dict):
        self.channels: dict[str, Channel] = self._load_channels(channels_config)
        self.delivery_queue: PriorityQueue[ScheduledDelivery] = PriorityQueue()
        
    async def publish_event(self, event: Event):
        """事件先进入符合 filter 的渠道，再按延迟入队"""
        for ch in self.channels.values():
            if ch.matches_event(event):
                # 应用 distortion + amplification
                distorted = ch.apply_distortion(event)
                delivery_time = self.current_time + timedelta(minutes=ch.latency_min)
                self.delivery_queue.put(
                    ScheduledDelivery(
                        time=delivery_time,
                        channel_id=ch.id,
                        content=distorted,
                        targets=ch.subscribers
                    )
                )
    
    async def publish_speak(self, speak: SpeakContent, agent: str):
        """Agent 发声 → 通过他的 broadcast channel 路由"""
        channel = self.get_agent_outbound_channel(agent)
        await self.publish_event(speak.as_event())
    
    async def publish_price_signal(self, new_price: float):
        """价格变化作为信息源"""
        ev = Event(type="price_signal", magnitude=..., content=new_price)
        await self.publish_event(ev)
    
    async def advance_tick(self):
        """处理延迟队列：把到时间的消息送达"""
        while not self.delivery_queue.empty():
            top = self.delivery_queue.peek()
            if top.time > self.current_time:
                break
            delivery = self.delivery_queue.get()
            for agent_id in delivery.targets:
                self.agent_inbox[agent_id].push(delivery.content)
```

### 3.4 Agent Runtime

`backend/agents/runtime.py`

```python
class AgentRuntime:
    """
    管理 2000 个 agent 实例
    """
    def __init__(self, agent_configs: list[AgentConfig]):
        self.agents: dict[str, Agent] = {
            cfg.id: Agent.from_config(cfg) for cfg in agent_configs
        }
        self.inboxes: dict[str, AgentInbox] = {...}
        
    def get_triggered(self, current_time: datetime) -> list[Agent]:
        """检查哪些 agent 应该决策"""
        triggered = []
        for agent in self.agents.values():
            if agent.should_decide(current_time, self.inboxes[agent.id]):
                triggered.append(agent)
        return triggered
    
    async def run_decisions_concurrent(
        self, agents: list[Agent], llm_provider: LLMProvider
    ) -> list[Decision]:
        """并发执行所有触发 agent 的决策"""
        tasks = [
            agent.decide(self.inboxes[agent.id], llm_provider)
            for agent in agents
        ]
        decisions = await asyncio.gather(*tasks, return_exceptions=True)
        return [d for d in decisions if isinstance(d, Decision)]
```

```python
class Agent:
    """单个 agent 的实例"""
    
    def should_decide(self, now, inbox) -> bool:
        """决策触发检查（多条件 or）"""
        if self.last_decision_time + self.thinking_interval <= now:
            return True
        if inbox.has_important_message(threshold=self.importance_filter):
            return True
        if self.position_loss_exceeds(self.stop_loss):
            return True
        return False
    
    async def decide(self, inbox, llm_provider) -> Decision:
        # 1. 构造 prompt（persona + 状态 + 最新信息）
        prompt = self.build_prompt(inbox.consume_unread(), market_state)
        
        # 2. 调 LLM
        response = await llm_provider.complete(
            system=self.persona_prompt,
            user=prompt,
            model=self.llm_model,
        )
        
        # 3. 解析 JSON
        decision = parse_decision(response)
        
        # 4. 更新自己的状态
        self.last_decision_time = now
        self.recent_decisions.append(decision)
        
        return decision
```

---

## 4. LLM Provider 抽象（关键）

这是整个系统的"换血"点 —— 三种模式可切换。

`backend/llm/provider.py`

```python
from abc import ABC, abstractmethod
import asyncio
from typing import Literal

class LLMProvider(ABC):
    @abstractmethod
    async def complete(
        self, 
        system: str, 
        user: str, 
        model: str = "claude-haiku-4-5",
        max_tokens: int = 500,
    ) -> str:
        ...
    
    @property
    @abstractmethod
    def max_concurrency(self) -> int:
        ...


class ClaudeCliProvider(LLMProvider):
    """
    通过 subprocess 调本地 `claude -p`
    Dev 默认。并发约 5（本地资源限制）。
    """
    max_concurrency = 5
    
    def __init__(self):
        self.semaphore = asyncio.Semaphore(self.max_concurrency)
        
    async def complete(self, system, user, model=None, max_tokens=500):
        async with self.semaphore:
            full_prompt = f"<system>{system}</system>\n\n{user}"
            proc = await asyncio.create_subprocess_exec(
                "claude", "-p", full_prompt,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, _ = await proc.communicate()
            return stdout.decode().strip()


class AnthropicApiProvider(LLMProvider):
    """
    单 key Anthropic API。并发 ~50。
    用于 Test 阶段。
    """
    max_concurrency = 50
    
    def __init__(self, api_key: str):
        from anthropic import AsyncAnthropic
        self.client = AsyncAnthropic(api_key=api_key)
        self.semaphore = asyncio.Semaphore(self.max_concurrency)
        
    async def complete(self, system, user, model="claude-haiku-4-5", max_tokens=500):
        async with self.semaphore:
            response = await self.client.messages.create(
                model=model,
                system=system,
                messages=[{"role": "user", "content": user}],
                max_tokens=max_tokens,
            )
            return response.content[0].text


class KeyPoolProvider(LLMProvider):
    """
    50 keys × 每 key 40 concurrent = 2000 总并发
    用于 Production。
    """
    max_concurrency = 2000
    
    def __init__(self, api_keys: list[str], per_key_concurrency: int = 40):
        from anthropic import AsyncAnthropic
        self.clients = [AsyncAnthropic(api_key=k) for k in api_keys]
        self.semaphores = [
            asyncio.Semaphore(per_key_concurrency) for _ in api_keys
        ]
        self.next_key_idx = 0
        self.lock = asyncio.Lock()
        
    async def complete(self, system, user, model="claude-haiku-4-5", max_tokens=500):
        # 轮询选 key
        async with self.lock:
            idx = self.next_key_idx
            self.next_key_idx = (idx + 1) % len(self.clients)
        
        async with self.semaphores[idx]:
            client = self.clients[idx]
            response = await client.messages.create(
                model=model,
                system=system,
                messages=[{"role": "user", "content": user}],
                max_tokens=max_tokens,
            )
            return response.content[0].text


def build_llm_provider(mode: Literal["claude_cli", "api", "key_pool"], **kwargs) -> LLMProvider:
    if mode == "claude_cli":
        return ClaudeCliProvider()
    elif mode == "api":
        return AnthropicApiProvider(api_key=kwargs["api_key"])
    elif mode == "key_pool":
        return KeyPoolProvider(
            api_keys=kwargs["api_keys"],
            per_key_concurrency=kwargs.get("per_key_concurrency", 40),
        )
    else:
        raise ValueError(f"Unknown LLM mode: {mode}")
```

### 模式切换

环境变量控制：

```bash
# Dev (默认)
LLM_MODE=claude_cli

# Test
LLM_MODE=api
ANTHROPIC_API_KEY=sk-...

# Production
LLM_MODE=key_pool
ANTHROPIC_API_KEYS=sk-1,sk-2,...,sk-50
PER_KEY_CONCURRENCY=40
```

### LLM 响应缓存（节流神器）

```python
class CachedLLMProvider(LLMProvider):
    """包装任意 provider，加 prompt hash 缓存"""
    def __init__(self, inner: LLMProvider, ttl_min: int = 60):
        self.inner = inner
        self.cache: dict[str, tuple[str, datetime]] = {}
        self.ttl_min = ttl_min
    
    async def complete(self, system, user, **kwargs):
        key = hashlib.sha256((system + user).encode()).hexdigest()
        if key in self.cache:
            content, t = self.cache[key]
            if (datetime.now() - t).total_seconds() < self.ttl_min * 60:
                return content
        result = await self.inner.complete(system, user, **kwargs)
        self.cache[key] = (result, datetime.now())
        return result
```

可以省 30%+ 的调用（相同 persona + 相似 prompt 时复用）。

---

## 5. 并发架构

### 5.1 三种模式对比

| 模式 | 并发数 | 单 tick 决策数 | 单 tick wall-time | 1 日模拟 wall-time | 用途 |
|---|---|---|---|---|---|
| **Dev** (`claude -p`) | 5 | ≤ 300 | ~60s | ~24 hours | 逻辑验证、调试 |
| **Test** (1 API key) | 50 | ≤ 300 | ~6s | ~2.3 hours | 端到端流程 |
| **Prod** (50 keys × 40) | 2000 | ≤ 300 (单 tick) | ~0.5s | ~12 min | Demo、实时演示 |

> 假设：每 tick 触发约 300 个决策（不是每 tick 都全部 2000 个，因为决策触发是稀疏的）

### 5.2 并发安全设计

| 资源 | 保护方式 |
|---|---|
| Order Book | `asyncio.Lock`（撮合期间独占） |
| Agent State | 每个 agent 自己的 Lock，决策不重入 |
| Info Bus | `asyncio.Queue`（线程安全） |
| LLM Provider | 内置 Semaphore（控制并发） |

### 5.3 容错

- LLM 调用失败（超时/限流） → 重试 3 次，仍失败则 agent 跳过本 tick
- 单个 agent 异常不影响其他 agent
- 撮合失败 → 订单回滚，记日志

---

## 6. 前端架构

### 6.1 实时数据流

```
后端 SimulationEngine
        │
        │ 每 tick 后广播
        ▼
WebSocket Server (FastAPI)
        │
        │ 三类频道
        ├──▶ /ws/price       → 实时金价 + 订单簿摘要
        ├──▶ /ws/orders      → 成交流
        ├──▶ /ws/agents      → agent 状态变化
        ├──▶ /ws/events      → 事件流
        └──▶ /ws/info-spread → 信息扩散动画数据
        │
        ▼
Browser (Next.js)
   - Zustand store 接收 WS 消息
   - ECharts 实时更新
```

### 6.2 关键页面

#### 主视图 `/`

```
┌──────────────────────────────────────────────────────────────────┐
│  💰 金价曲线（实时 + 真实历史对照）                                │
│  ╭──────────────────────────────────────────────────────────────╮ │
│  │   ━━ 模拟价格    ┄┄ 真实历史                                  │ │
│  │                                       ╱╲                      │ │
│  │                                      ╱  ╲                     │ │
│  ╰──────────────────────────────────────────────────────────────╯ │
│  [▶ 播放] [⏸] [⏩ 2x/10x/100x] [⏮ 回到 tick 0] [💣 触发事件]     │
├─────────────────────┬────────────────────┬───────────────────────┤
│ 🎭 Agent 面板        │ 📊 订单流          │ 📰 信息流              │
│ ─────────────────── │ ──────────────     │ ──────────────         │
│ 央行   🟢 加仓中     │ T2-GS 卖 100 oz    │ Fed 暗示加息  ← 新事件 │
│ 桥水   🟡 持有       │ T5-DAMA 买 5 oz    │ Schiff: 金价见顶 ↑    │
│ Schiff 🔴 唱多       │ T2-HSBC 卖 200 oz  │ CNBC: 鸽派意外 ↑      │
│ 大妈群 🟢 抄底中     │ T5-FOMO-* 集体买    │ 微博: 金价要破 3000   │
│ FOMO   🔥 追涨       │ ...                │ ...                   │
│ ...                 │                    │                       │
├──────────────────────┴────────────────────┴───────────────────────┤
│ 情绪面板：🔥 FOMO 75%  |  😱 恐慌 12%  |  🛡 信仰 8%  |  🤔 怀疑 5% │
└──────────────────────────────────────────────────────────────────┘
```

#### Agent 详情页 `/agent/{id}`

```
T4-KOL-SCHIFF 的内心戏

身份: Peter Schiff（黄金死多大V）
粉丝: 1,000,000 真实 / 15 模拟死忠

最近决策（LLM 内心戏）:
─────────────────────────────────
[2026-05-14 10:35]
"刚看到 Fed 维持利率不变但措辞鸽派 —— 这就是我多年说的！
 美联储已经投降了。我要立刻发推让我的粉丝跟进。
 这是黄金大牛市的开始！"
→ 发推: "FED CAVED! Buy gold NOW! 🚀🥇"
→ 情绪: bullish_extreme

[2026-05-14 09:00]
"看到 CPI 数据出来。通胀比预期略高。
 这正好印证我的观点：通胀失控，美元贬值，金价必涨..."
→ 发推: "Inflation back to haunt us. Gold is the answer."
─────────────────────────────────

影响下游:
─────────────────────────────────
死忠粉 15 个全部跟单买入
T4-RD-GOLD 转载，热度 +85%
T5-FOMO 群体看到论坛热度 → 部分追涨
─────────────────────────────────
```

#### 信息扩散动画 `/info-spread`

可视化事件如何在 channels 之间传播：
- 事件源在中心
- 渠道作为节点，按层级展开
- 用动画展示信息流动
- 鼠标悬停看 (延迟、失真、放大)

#### 事件触发面板 `/scenarios`

- 列出 30 个剧本，用户可点击触发
- "Fed 鸽派意外"、"中东冲突升级"、"SVB 倒闭"等
- 触发后看价格 + agent 反应

#### 参数调节 `/params`

- 调节信息渠道的延迟 / 失真 / 放大
- 调节散户的从众系数
- 调节 LLM 模型选型（哪些 agent 用 Haiku vs Sonnet）

### 6.3 关键组件

```
frontend/components/
├── PriceChart.tsx            # ECharts 价格图
├── OrderFlowList.tsx         # 订单流瀑布
├── AgentPanel.tsx            # agent 状态面板
├── AgentDetailDrawer.tsx     # agent 详情抽屉
├── InfoStreamFeed.tsx        # 事件流
├── SentimentBar.tsx          # 情绪条
├── InfoSpreadGraph.tsx       # 信息扩散动画（D3 / vis-network）
├── ScenarioTrigger.tsx       # 剧本触发按钮组
├── ParamControl.tsx          # 参数调节
└── TickClock.tsx             # 模拟时钟
```

---

## 7. 数据模型与持久化

### 7.1 核心表

```sql
-- 模拟会话
CREATE TABLE simulations (
    id UUID PRIMARY KEY,
    started_at TIMESTAMP,
    config JSONB,
    status TEXT  -- running | paused | completed
);

-- Agent 状态快照（每 N tick 一次）
CREATE TABLE agent_state_snapshots (
    simulation_id UUID,
    tick INT,
    agent_id TEXT,
    position_oz DOUBLE,
    cash DOUBLE,
    sentiment TEXT,
    last_decision JSONB,
    PRIMARY KEY (simulation_id, tick, agent_id)
);

-- 订单簿事件（成交记录）
CREATE TABLE trades (
    id BIGSERIAL,
    simulation_id UUID,
    tick INT,
    buyer_id TEXT,
    seller_id TEXT,
    price DOUBLE,
    size_oz DOUBLE,
    timestamp TIMESTAMP
);

-- 信息流事件
CREATE TABLE info_events (
    id BIGSERIAL,
    simulation_id UUID,
    tick INT,
    source_id TEXT,
    channel_id TEXT,
    receiver_id TEXT,
    content_raw TEXT,
    content_distorted TEXT,
    delivery_delay_min INT,
    timestamp TIMESTAMP
);

-- LLM 决策日志（重要！这是"内心戏"来源）
CREATE TABLE llm_decisions (
    id BIGSERIAL,
    simulation_id UUID,
    tick INT,
    agent_id TEXT,
    prompt TEXT,
    response TEXT,
    parsed_decision JSONB,
    elapsed_ms INT,
    timestamp TIMESTAMP
);
```

### 7.2 Redis 用途

| Key | 内容 | TTL |
|---|---|---|
| `agent:state:{id}` | agent 实时状态 | 永久 |
| `orderbook:bids` | 买盘 SortedSet | 永久 |
| `orderbook:asks` | 卖盘 SortedSet | 永久 |
| `info:inbox:{agent_id}` | agent 收件箱 List | 1 tick |
| `llm:cache:{hash}` | LLM 响应缓存 | 1 h |
| `price:current` | 当前价 | 实时 |
| `pubsub:tick` | tick 广播 | — |

---

## 8. Repo 结构

```
predict_gold/
├── README.md
├── ECOSYSTEM.md              # 生态地图圣经
├── ARCHITECTURE.md           # 本文件
├── ROADMAP.md                # 详细路线（可后期拆出）
├── pyproject.toml
├── docker-compose.yml
├── .env.example
├── Makefile                  # make dev / make test / make prod
│
├── backend/
│   ├── __init__.py
│   ├── main.py               # FastAPI app
│   ├── config.py             # Pydantic settings
│   ├── sim/
│   │   ├── engine.py         # SimulationEngine
│   │   ├── time.py           # 模拟时钟
│   │   └── state.py          # 全局状态
│   ├── agents/
│   │   ├── base.py           # Agent 基类
│   │   ├── runtime.py        # AgentRuntime
│   │   ├── personas.py       # persona 模板
│   │   ├── tier0.py          # T0 实现
│   │   ├── tier1.py          # T1 政策制定者
│   │   ├── ...
│   │   └── tier8.py
│   ├── market/
│   │   ├── order_book.py     # 撮合引擎
│   │   └── algos.py          # VWAP/TWAP/Iceberg
│   ├── events/
│   │   ├── info_bus.py       # 信息总线
│   │   ├── channels.py       # 渠道路由
│   │   └── scenarios.py      # 剧本库
│   ├── llm/
│   │   ├── provider.py       # 三种 provider
│   │   ├── cache.py          # 响应缓存
│   │   └── prompts.py        # prompt 工具
│   ├── data/
│   │   ├── real_prices.py    # 真实金价导入
│   │   └── historical_events.py
│   ├── api/
│   │   ├── rest.py           # REST 端点
│   │   └── ws.py             # WebSocket
│   └── persistence/
│       ├── db.py             # SQLite/Postgres
│       └── redis_cli.py
│
├── frontend/
│   ├── package.json
│   ├── next.config.js
│   ├── tailwind.config.ts
│   ├── app/
│   │   ├── page.tsx          # 主视图
│   │   ├── agent/[id]/page.tsx
│   │   ├── info-spread/page.tsx
│   │   ├── scenarios/page.tsx
│   │   └── params/page.tsx
│   ├── components/           # 见 §6.3
│   ├── lib/
│   │   ├── ws.ts             # WebSocket client
│   │   ├── api.ts            # REST client
│   │   └── store.ts          # Zustand
│   └── public/
│
├── configs/
│   ├── agents/
│   │   ├── tier0.yaml        # 50 T0 agent
│   │   ├── tier1.yaml        # 50 T1
│   │   ├── tier2.yaml        # 500 T2
│   │   ├── tier3.yaml        # 50 T3
│   │   ├── tier4.yaml        # 150 T4
│   │   ├── tier5_templates.yaml  # 20 散户亚种模板
│   │   ├── tier5_instances.json  # 生成的 1100 散户实例
│   │   ├── tier6.yaml        # 30 事件源
│   │   ├── tier7.yaml        # 20 暗流
│   │   └── tier8.yaml        # 50 机制 agent
│   ├── channels.yaml         # 信息渠道定义
│   ├── scenarios/            # 30 个剧本 yaml
│   └── llm.yaml              # LLM 模型分配
│
├── scripts/
│   ├── gen_retail_instances.py  # 用 LLM 生成 1100 散户人设
│   ├── run_dev.sh
│   ├── run_test.sh
│   └── run_prod.sh
│
└── tests/
    ├── test_order_book.py
    ├── test_info_bus.py
    ├── test_agent_decision.py
    └── test_scenarios.py
```

---

## 9. 实施路线（Roadmap）

### Phase 0 — 脚手架（1-2 天）

**目标**：跑得起来。

- [ ] 初始化 repo（`pyproject.toml`、`package.json`、`docker-compose.yml`）
- [ ] FastAPI hello world + Next.js hello world
- [ ] WebSocket 通道 demo（每秒推送时间戳）
- [ ] Docker 跑通
- [ ] CI（lint + 简单测试）

**验收**：`make dev` 后浏览器看到 "tick: 0, 1, 2..." 实时更新。

---

### Phase 1 — 灵魂（1 周）

**目标**：核心循环跑通，能看到金价在事件冲击下"动起来"。

- [ ] 订单簿 + 撮合引擎实现 + 测试
- [ ] 信息总线 + 信道路由 + 延迟队列
- [ ] LLM Provider 抽象（先实现 `ClaudeCliProvider`）
- [ ] Agent 基类 + 决策循环
- [ ] **30 个核心 agent**（最小可信集）：
  - T1-FED, T1-FED-POWELL
  - T2-GS-COMMODITY, T2-JPM-COMMODITY, T2-HSBC-COMMODITY, T2-BRIDGEWATER, T2-PAULSON-GOLD
  - T4-BB-TERMINAL, T4-REUTERS, T4-CNBC, T4-FT
  - T4-KOL-SCHIFF, T4-KOL-LYN-ALDEN, T4-KOL-MALONEY
  - T5-DIE-HARD-KOL × 5
  - T5-FOMO × 5
  - T5-CONTRARIAN × 3
  - T5-DCA-PASSIVE × 5
- [ ] 1 个剧本：Fed 鸽派意外
- [ ] 极简前端：价格曲线 + agent 列表 + 事件流

**验收**：触发"Fed 鸽派意外"剧本，能在浏览器看到：
- 价格在 10-60 模拟分钟内上涨
- KOL 大V 跟着发推
- FOMO 散户随后买入
- 内心戏面板有 Schiff 的推理

---

### Phase 2 — 血肉（2-3 周）

**目标**：丰满 agent + 反身性回环 + 20 个散户亚种。

- [ ] 扩展到 **500 个 agent**：
  - T0 跨资产环境 50 个
  - T1 完整政策制定者 50 个
  - T2 主要机构 100 个（30 投行桌、20 对冲基金、20 主权基金、20 ETF、10 HFT）
  - T3 产业链核心 20 个
  - T4 媒体 + KOL 50 个
  - T5 散户全部 20 个亚种 × 平均 10 实例 = 200 个
  - T6 事件源 30 个
- [ ] **反身性闭环**：实现"价格 → 媒体跟进 → KOL 喊话 → FOMO" 完整回环
- [ ] **传言机制**：T5-RUMOR-BELIEVER + 微信群渠道
- [ ] **模仿网络**：KOL → 死忠粉的强连接
- [ ] LLM 决策日志持久化（"内心戏"数据源）
- [ ] 切换到 `AnthropicApiProvider`（单 key）以加速测试
- [ ] 10 个剧本

**验收**：能跑出一段 1 模拟周的市场，能看到：
- 趋势出现 + 反身性放大
- 黑天鹅事件（如 SVB）冲击 → 各 agent 反应链 → 价格反应
- 大V 喊单 → 死忠跟单 → 论坛热度 → 二级传播

---

### Phase 3 — 全量（2-3 周）

**目标**：扩展到 2000 个 agent + 历史对照。

- [ ] 用脚本生成 1100 个散户实例（LLM 一次性给每个人写人设）
- [ ] 扩展到完整 500 个 T2 机构
- [ ] T4 完整 150 个信息生产者（包括中文 KOL 圈）
- [ ] T7 暗流 + T8 机制 agent
- [ ] 30 个完整剧本
- [ ] **真实金价数据导入**（yfinance / Wind）
- [ ] **历史对照面板**（模拟价 vs 真实价）
- [ ] 实现 `KeyPoolProvider`（即使没 50 key，先准备好）
- [ ] LLM 响应缓存
- [ ] 性能优化（撮合、序列化、WS 推送）

**验收**：
- 跑通 2000 agent 模拟 1 个月
- 与真实 2024 同期价格曲线对比，方向性合理
- 主要事件（FOMC、CPI、地缘）都能复现

---

### Phase 4 — 皮相（2-3 周）

**目标**：精装 Web 产品，可演示可分享。

- [ ] **高级可视化**：
  - 信息扩散动画（D3 force-directed graph）
  - 订单流瀑布
  - Agent 情绪雷达图
- [ ] **内心戏面板**：实时显示关键 agent 的 LLM reasoning
- [ ] **剧本库 UI**：30 个剧本可点击触发
- [ ] **参数面板**：实时调节渠道延迟 / 散户从众系数
- [ ] **多倍速**：1x / 10x / 100x / 1000x 加速
- [ ] **回放**：能回到任意 tick 重看
- [ ] **导出**：模拟结果导出 CSV + 复盘报告（LLM 生成）
- [ ] **部署**：docker compose 一键拉起，配 domain 可对外
- [ ] **README + 演示视频**

**验收**：能给任何人发链接 + 30 分钟内让他玩明白。

---

### Phase 5 — Production 切换（拿到 50 个 key 之后）

- [ ] `LLM_MODE=key_pool`，跑出 ~30s/模拟日的接近实时性
- [ ] 完善限流 + 重试 + 监控
- [ ] 横向扩展（如果需要）

---

## 10. 运维与部署

### 10.1 docker-compose.yml（Dev）

```yaml
version: '3.8'
services:
  postgres:
    image: postgres:16
    environment:
      POSTGRES_PASSWORD: predict_gold
    volumes: [db_data:/var/lib/postgresql/data]
    ports: ["5432:5432"]
  
  redis:
    image: redis:7-alpine
    ports: ["6379:6379"]
  
  backend:
    build: ./backend
    env_file: .env
    volumes: [./backend:/app, ./configs:/configs]
    ports: ["8000:8000"]
    depends_on: [postgres, redis]
    command: uvicorn main:app --host 0.0.0.0 --reload
  
  frontend:
    build: ./frontend
    volumes: [./frontend:/app]
    ports: ["3000:3000"]
    command: npm run dev

volumes:
  db_data:
```

### 10.2 环境变量

```bash
# LLM
LLM_MODE=claude_cli  # claude_cli | api | key_pool
ANTHROPIC_API_KEY=                # for api mode
ANTHROPIC_API_KEYS=               # for key_pool mode (comma-sep)
PER_KEY_CONCURRENCY=40
LLM_CACHE_TTL_MIN=60

# DB
DATABASE_URL=postgresql://...
REDIS_URL=redis://localhost:6379

# Sim
SIM_TICK_MS_REAL=100              # wall-clock 间隔
SIM_TICK_MINUTES_SIM=1            # 模拟分钟数/tick
MAX_TICKS=1380                    # 1 模拟日

# Misc
LOG_LEVEL=INFO
```

### 10.3 性能预算（粗估）

| 指标 | 预算 |
|---|---|
| 单次 LLM 调用响应 | < 5s |
| 单次撮合 tick | < 10 ms |
| 单次信息扩散 tick | < 50 ms |
| WebSocket 推送延迟 | < 100 ms |
| Postgres 写入压力 | < 1000 ins/s |
| Redis 操作 | < 10000 ops/s |
| 内存（2000 agent） | < 4 GB |

---

**文档版本**：v0.1（初稿）
**最后更新**：2026-05-14
**状态**：等待用户审阅 + 迭代
