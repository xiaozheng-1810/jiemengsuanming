# API 接口设计文档 — 星梦智能助手

**版本**：v1.0
**日期**：2026-08-04
**状态**：初稿
**Base URL**：`http://localhost:8000`

---

## 1. 通用说明

### 1.1 认证方式

除注册、登录外，其余接口均需认证。前端在请求头携带 Token：

```
Authorization: Bearer <token>
```

Token 由登录接口颁发，存储于 `sessions` 表，过期时间由"记住密码"决定（7 天 / 24 小时）。

**Token 校验流程**：

1. 前端在请求头携带 `Authorization: Bearer <token>`
2. 后端中间件取出 token，在 `sessions` 表按 token 查询会话
3. 校验会话是否存在、是否属于当前用户
4. 校验 `expires_at` 是否早于当前时间：过期则返回 `40101`
5. 校验通过后将 `user_id` 注入本次请求上下文

> 前端统一约定：任一接口返回 `401` / `40101` 时，清除本地 token 并跳转登录页，提示"登录已过期，请重新登录"。

### 1.2 统一响应格式

所有接口统一返回：

```json
{
  "code": 0,
  "message": "成功",
  "data": {}
}
```

- `code = 0` 表示成功，非 0 表示错误
- 失败时 `data` 为 `null`

**HTTP 状态码与业务码映射**

| HTTP 状态码 | 业务 code | 含义 |
|---|---|---|
| 200 | 0 | 成功 |
| 400 | 40001 | 参数校验失败 |
| 401 | 40101 | 未登录或登录过期 |
| 403 | 40301 | 无权访问他人数据 |
| 404 | 40401 | 资源不存在 |
| 500 | 50001 / 50002 | 服务器内部错误 / AI 调用失败或超时 |

### 1.3 错误码约定

| code | 含义 |
|---|---|
| 0 | 成功 |
| 40001 | 参数校验失败 |
| 40101 | 未登录或登录过期 |
| 40301 | 无权访问他人数据 |
| 40401 | 资源不存在 |
| 50001 | 服务器内部错误 |
| 50002 | AI 调用失败 / 超时 |

### 1.4 统一错误响应示例

所有错误响应统一为 `{ "code", "message", "data": null }` 结构，示例：

| 业务 code | 响应体 |
|---|---|
| 40001 | `{ "code": 40001, "message": "用户名已存在", "data": null }` |
| 40101 | `{ "code": 40101, "message": "请先登录", "data": null }` |
| 40301 | `{ "code": 40301, "message": "无权访问该记录", "data": null }` |
| 40401 | `{ "code": 40401, "message": "该记录不存在或已被删除", "data": null }` |
| 50001 | `{ "code": 50001, "message": "服务器内部错误", "data": null }` |
| 50002 | `{ "code": 50002, "message": "分析生成失败，请稍后重试", "data": null }` |

---

## 2. 接口总览（共 9 个）

| # | 方法 | 路径 | 功能 | 认证 |
|---|---|---|---|---|
| 1 | POST | `/api/register` | 用户注册 | 否 |
| 2 | POST | `/api/login` | 用户登录 | 否 |
| 3 | POST | `/api/logout` | 退出登录 | 是 |
| 4 | GET | `/api/user` | 获取当前用户信息 | 是 |
| 5 | POST | `/api/constellation` | 星座分析 | 是 |
| 6 | POST | `/api/dream` | 周公解梦 | 是 |
| 7 | GET | `/api/history` | 历史记录列表 | 是 |
| 8 | GET | `/api/history/{id}` | 历史记录详情 | 是 |
| 9 | DELETE | `/api/history/{id}` | 删除历史记录 | 是 |

---

## 3. 认证模块

### 3.1 用户注册

`POST /api/register`

**请求参数**

| 字段 | 类型 | 必填 | 规则 |
|---|---|---|---|
| username | string | 是 | 3~20 字符，中文/字母/数字/下划线 |
| password | string | 是 | 6~20 个字符 |
| email | string | 是 | 标准邮箱格式 |

**请求示例**

```json
{
  "username": "星梦探索者",
  "password": "123456",
  "email": "user@example.com"
}
```

> **说明**：注册表单的「确认密码」为纯前端本地校验字段（须与密码一致），**不提交后端**。

**响应示例**

```json
{
  "code": 0,
  "message": "注册成功",
  "data": { "user_id": 1, "username": "星梦探索者" }
}
```

**异常场景**

| 场景 | code | message |
|---|---|---|
| 用户名已存在 | 40001 | 用户名已存在 |
| 邮箱已被注册 | 40001 | 邮箱已被注册 |
| 格式不正确 | 40001 | 用户名/密码/邮箱格式不正确 |

---

### 3.2 用户登录

`POST /api/login`

**请求参数**

| 字段 | 类型 | 必填 | 规则 |
|---|---|---|---|
| account | string | 是 | 用户名或邮箱 |
| password | string | 是 | 6~20 个字符 |
| remember | boolean | 否 | 是否记住密码，默认 false（勾选后会话 7 天，否则 24 小时） |

**请求示例**

```json
{
  "account": "星梦探索者",
  "password": "123456",
  "remember": true
}
```

**响应示例**

```json
{
  "code": 0,
  "message": "登录成功",
  "data": {
    "token": "a1b2c3...",
    "expires_in": 604800,
    "user": { "user_id": 1, "username": "星梦探索者", "email": "user@example.com" }
  }
}
```

> `expires_in` 单位秒：记住密码 = 604800（7 天），未记住 = 86400（24 小时）。

**异常场景**

| 场景 | code | message |
|---|---|---|
| 账号或密码为空 | 40001 | 账号不能为空 / 密码不能为空 |
| 账号或密码不匹配 | 40101 | 用户名或密码错误 |

> **说明**：账号或密码不匹配统一复用 `40101`「用户名或密码错误」，不区分账号不存在与密码错误，避免泄露账号信息。

---

### 3.3 退出登录

`POST /api/logout`

**请求参数**：无（需携带 Token）

**响应示例**

```json
{ "code": 0, "message": "退出登录成功", "data": null }
```

**异常场景**：`40101` 未登录或 Token 无效

---

### 3.4 获取当前用户信息

`GET /api/user`

**请求参数**：无（需携带 Token）

**响应示例**

```json
{
  "code": 0,
  "message": "成功",
  "data": {
    "user_id": 1,
    "username": "星梦探索者",
    "email": "user@example.com",
    "created_at": "2026-08-04 10:00:00"
  }
}
```

**异常场景**：`40101` 未登录或 Token 已过期

---

## 4. 功能模块

### 4.1 星座分析

`POST /api/constellation`

**请求参数**

| 字段 | 类型 | 必填 | 规则 |
|---|---|---|---|
| birth_date | string | 是 | 出生日期，格式 `YYYY-MM-DD`（年份 1970~2010） |
| birth_time | string | 是 | 出生时间，格式 `HH:MM`（00:00~23:59） |
| birth_place | string | 是 | 出生地点（城市） |
| gender | string | 是 | 男 / 女 |
| emotion_status | string | 是 | 单身 / 恋爱 / 已婚 |
| occupation | string | 是 | 职业身份 |
| focus | string | 是 | 测算关注点 |

**请求示例**

```json
{
  "birth_date": "1995-10-28",
  "birth_time": "14:30",
  "birth_place": "北京",
  "gender": "女",
  "emotion_status": "恋爱",
  "occupation": "设计师",
  "focus": "事业与感情"
}
```

**响应示例**

```json
{
  "code": 0,
  "message": "分析成功",
  "data": {
    "record_id": 12,
    "zodiac_sign": "天蝎座",
    "report": {
      "zodiac_sign": "天蝎座",
      "trait": "深沉神秘、洞察力极强……",
      "fortune": {
        "career": "事业上潜力释放……",
        "love": "感情中真诚而炽烈……",
        "health": "注意劳逸结合……"
      },
      "lucky_color": ["紫黑色", "红色"],
      "lucky_number": [8, 18],
      "suggestion": "适当放下戒备，信任他人……"
    }
  }
}
```

**说明**
- 星座类型由后端根据 `birth_date` 自动推算
- AI 生成报告后**自动保存**至 `constellation_records`（关联当前用户）

**异常场景**

| 场景 | code | message |
|---|---|---|
| 必填字段缺失 | 40001 | 请选择出生日期 / 请填写出生地点 等 |
| 未登录 | 40101 | 请先登录 |
| AI 超时（>10 秒） | 50002 | 分析中，请稍后再试 |
| AI 调用失败 | 50002 | 分析生成失败，请稍后重试 |

---

### 4.2 周公解梦

`POST /api/dream`

**请求参数**

| 字段 | 类型 | 必填 | 规则 |
|---|---|---|---|
| dream_content | string | 是 | 梦境内容，至少 10 个字符 |
| dream_time | string | 是 | 做梦时间，如：昨晚 |
| gender | string | 是 | 男 / 女 |
| age_group | string | 是 | 18-25 / 26-35 / 36-45 / 46-55 / 56+ |
| occupation | string | 是 | 职业 |
| recent_state | string | 是 | 近期状态 |
| focus | string | 是 | 解梦关注点 |

**请求示例**

```json
{
  "dream_content": "我梦到自己在夜晚的湖边散步，水面泛着银光……",
  "dream_time": "昨晚",
  "gender": "女",
  "age_group": "26-35",
  "occupation": "设计师",
  "recent_state": "压力大",
  "focus": "事业"
}
```

**响应示例**

```json
{
  "code": 0,
  "message": "解梦成功",
  "data": {
    "record_id": 5,
    "report": {
      "meaning": "梦见水流，主财运与情绪的流动……",
      "interpretation": {
        "career": "事业上……",
        "love": "感情中……",
        "health": "健康上……"
      },
      "suggestions": [
        "若梦中水是清亮的，近期适合把握投资与晋升机会。",
        "建议放慢节奏，多做户外放松。"
      ],
      "evaluation": "普通"
    }
  }
}
```

**说明**
- AI 生成解读后**自动保存**至 `dream_records`（关联当前用户）

**异常场景**

| 场景 | code | message |
|---|---|---|
| 梦境内容少于 10 字符 | 40001 | 至少输入 10 个字符 |
| 必填字段缺失 | 40001 | 请输入做梦时间 等 |
| 未登录 | 40101 | 请先登录 |
| AI 超时（>10 秒） | 50002 | 解梦中，请稍后再试 |
| AI 调用失败 | 50002 | 解梦生成失败，请稍后重试 |

---

## 5. 历史记录模块

### 5.1 历史记录列表

`GET /api/history`

**请求参数**（Query 参数，均需携带 Token）

| 字段 | 类型 | 必填 | 规则 |
|---|---|---|---|
| type | string | 否 | 记录类型筛选：`constellation` / `dream`，不传返回全部 |
| page | int | 否 | 页码，默认 1 |
| page_size | int | 否 | 每页条数，默认 10 |

**响应示例**

```json
{
  "code": 0,
  "message": "成功",
  "data": {
    "total": 23,
    "page": 1,
    "page_size": 10,
    "total_pages": 3,
    "records": [
      {
        "record_id": 12,
        "type": "constellation",
        "keyword": "天蝎座",
        "summary": "深沉神秘、洞察力极强……",
        "created_at": "2026-08-04 21:30:00"
      },
      {
        "record_id": 5,
        "type": "dream",
        "keyword": "湖水",
        "summary": "梦见水流，主财运与情绪的流动……",
        "created_at": "2026-08-03 20:05:00"
      }
    ]
  }
}
```

**说明**
- 仅返回**当前登录用户**的记录（后端按 `user_id` 过滤）
- 按 `created_at` **倒序**排列（最新在前）
- `page_size` 回显实际每页条数，`total_pages` 为总页数，前端据此渲染分页控件
- 记录为空时返回 `total: 0`、`records: []`，前端展示空状态

**异常场景**：`40101` 未登录或 Token 已过期

---

### 5.2 历史记录详情

`GET /api/history/{id}`

**请求参数**（需携带 Token）

| 字段 | 类型 | 说明 |
|---|---|---|
| id | int | 路径参数，记录 ID |

**响应示例（星座分析类型）**

```json
{
  "code": 0,
  "message": "成功",
  "data": {
    "record_id": 12,
    "type": "constellation",
    "created_at": "2026-08-04 21:30:00",
    "input": {
      "birth_date": "1995-10-28",
      "birth_time": "14:30",
      "birth_place": "北京",
      "gender": "女",
      "emotion_status": "恋爱",
      "occupation": "设计师",
      "focus": "事业与感情"
    },
    "report": {
      "zodiac_sign": "天蝎座",
      "trait": "……",
      "fortune": { "career": "……", "love": "……", "health": "……" },
      "lucky_color": ["紫黑色", "红色"],
      "lucky_number": [8, 18],
      "suggestion": "……"
    }
  }
}
```

**响应示例（周公解梦类型）**

```json
{
  "code": 0,
  "message": "成功",
  "data": {
    "record_id": 5,
    "type": "dream",
    "created_at": "2026-08-03 20:05:00",
    "input": {
      "dream_content": "我梦到自己在夜晚的湖边散步……",
      "dream_time": "昨晚",
      "gender": "女",
      "age_group": "26-35",
      "occupation": "设计师",
      "recent_state": "压力大",
      "focus": "事业"
    },
    "report": {
      "meaning": "……",
      "interpretation": { "career": "……", "love": "……", "health": "……" },
      "suggestions": ["……"],
      "evaluation": "普通"
    }
  }
}
```

**异常场景**

| 场景 | code | message |
|---|---|---|
| 未登录 | 40101 | 请先登录 |
| 记录不存在 | 40401 | 该记录不存在或已被删除 |
| 访问他人记录 | 40301 | 无权访问该记录 |

---

### 5.3 删除历史记录

`DELETE /api/history/{id}`

**请求参数**（需携带 Token）

| 字段 | 类型 | 说明 |
|---|---|---|
| id | int | 路径参数，记录 ID |

**响应示例**

```json
{ "code": 0, "message": "删除成功", "data": null }
```

**异常场景**

| 场景 | code | message |
|---|---|---|
| 未登录 | 40101 | 请先登录 |
| 记录不存在 | 40401 | 该记录不存在或已被删除 |
| 访问他人记录 | 40301 | 无权删除该记录 |

---

## 6. 接口与需求对照表

| 需求功能 | 对应接口 |
|---|---|
| 用户注册 | `POST /api/register` |
| 用户登录（记住密码） | `POST /api/login` |
| 退出登录 | `POST /api/logout` |
| 主页面显示用户名 | `GET /api/user` |
| 星座分析 | `POST /api/constellation` |
| 周公解梦 | `POST /api/dream` |
| 历史记录列表（倒序/筛选/分页/空状态） | `GET /api/history` |
| 历史记录详情 | `GET /api/history/{id}` |
| 删除历史记录（确认弹窗） | `DELETE /api/history/{id}` |

---

## 7. AI 输出契约与容错

### 7.1 概述

星座分析、周公解梦的 `report` 字段由 DeepSeek API 生成，以 JSON 字符串形式存入数据库。为保证报告结构稳定可解析，后端须对 AI 输出执行**合法性校验与容错降级**。

### 7.2 星座分析 report 结构（6 项）

| 字段 | 类型 | 约束 |
|---|---|---|
| zodiac_sign | string | 非空，星座名称（由后端推算，report 中回显） |
| trait | string | 非空，性格特点分析 |
| fortune | object | 必含 `career` / `love` / `health` 三个 string 字段 |
| lucky_color | string[] | 长度 1~2 |
| lucky_number | int[] | 长度 1~3 |
| suggestion | string | 非空，建议和提醒 |

```json
{
  "zodiac_sign": "天蝎座",
  "trait": "深沉神秘、洞察力极强……",
  "fortune": { "career": "……", "love": "……", "health": "……" },
  "lucky_color": ["紫黑色", "红色"],
  "lucky_number": [8, 18],
  "suggestion": "……"
}
```

### 7.3 周公解梦 report 结构（4 项）

| 字段 | 类型 | 约束 |
|---|---|---|
| meaning | string | 非空，梦境核心寓意 |
| interpretation | object | 必含 `career` / `love` / `health` 三个 string 字段 |
| suggestions | string[] | 长度 3~5 |
| evaluation | string | 枚举：`好梦` / `普通` / `需要注意` |

```json
{
  "meaning": "梦见水流，主财运与情绪的流动……",
  "interpretation": { "career": "……", "love": "……", "health": "……" },
  "suggestions": ["……", "……"],
  "evaluation": "普通"
}
```

### 7.4 提示词约束

- 后端组装提示词时，须明确要求 AI **严格按上述 JSON 结构输出**，并附字段说明与示例
- 对个数有硬性要求的项（幸运色 1~2、幸运数字 1~3、建议 3~5 条）须在提示词中显式强调

### 7.5 校验与容错流程

1. AI 返回后，后端尝试解析 JSON；解析失败 → **重试 1 次**
2. 重试仍失败，或解析成功但**结构校验不通过**（缺少必填字段、类型错误、数组长度越界、`evaluation` 不在枚举内）→ 返回 `50002`「分析生成失败 / 解梦生成失败，请稍后重试」
3. 校验通过后才允许**写入数据库**并返回前端
4. 前端渲染时按契约结构展示；个别内容缺失时**降级展示**（显示占位文案，不白屏）

### 7.6 超时控制

- 后端调用 DeepSeek API 设置 **10 秒超时**
- 超时视为失败，星座分析返回 `50002`「分析中，请稍后再试」，周公解梦返回 `50002`「解梦中，请稍后再试」
- DeepSeek API Key 通过环境变量（`.env`）配置，不入代码、不入库
