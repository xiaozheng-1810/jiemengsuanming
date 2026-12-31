# -*- coding: utf-8 -*-
"""
星梦智能助手 - API 接口测试脚本

覆盖《开发文档/API接口设计.md》全部 9 个接口，含正常与异常场景。
- 认证模块：注册 / 登录 / 退出 / 当前用户
- 星座分析：参数校验 / 真实 AI 生成 6 项报告
- 周公解梦：参数校验 / 真实 AI 生成 4 项报告
- 历史记录：列表 / 筛选 / 分页 / 详情 / 删除 / 数据隔离

运行前提：后端服务已启动（cd backend && uv run uvicorn app.main:app --port 8000）
运行方式：python test/api_test.py
依赖：仅 Python 标准库
"""
import json
import sys
import time
import urllib.error
import urllib.request

BASE = 'http://localhost:8000'
PASS = 0
FAIL = 0
FAIL_DETAILS = []


def api(method, path, token=None, body=None):
    """发送 HTTP 请求，返回 (http_status, body_dict)"""
    url = BASE + path
    data = json.dumps(body, ensure_ascii=False).encode('utf-8') if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header('Content-Type', 'application/json')
    if token:
        req.add_header('Authorization', 'Bearer ' + token)
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return resp.status, json.loads(resp.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode('utf-8'))
        except Exception:
            return e.code, None
    except Exception as e:
        return None, {'error': str(e)}


def check(name, cond, detail=''):
    """记录测试结果并打印"""
    global PASS, FAIL
    if cond:
        PASS += 1
        print('PASS | ' + name)
    else:
        FAIL += 1
        FAIL_DETAILS.append((name, detail))
        print('FAIL | ' + name + (' | ' + detail if detail else ''))


def code_of(resp):
    _, body = resp
    return body.get('code') if isinstance(body, dict) else None


def data_of(resp):
    _, body = resp
    return body.get('data') if isinstance(body, dict) else None


def main():
    suffix = str(int(time.time()))[-6:]
    username = 'tester' + suffix
    othername = 'other' + suffix
    email = username + '@example.com'
    password = '123456'

    # ---------- 认证模块 ----------
    print('========== 1. 认证模块（注册/登录/当前用户/退出） ==========')
    resp = api('POST', '/api/register', body={'username': username, 'password': password, 'email': email})
    check('注册成功', code_of(resp) == 0, json.dumps(resp, ensure_ascii=False))

    resp = api('POST', '/api/register', body={'username': username, 'password': '654321', 'email': 'x@example.com'})
    check('重复用户名 → 40001', code_of(resp) == 40001, json.dumps(resp, ensure_ascii=False))

    resp = api('POST', '/api/register', body={'username': othername + 'x', 'password': '654321', 'email': email})
    check('重复邮箱 → 40001', code_of(resp) == 40001, json.dumps(resp, ensure_ascii=False))

    resp = api('POST', '/api/register', body={'username': 'ab', 'password': password, 'email': 'bad'})
    check('格式错误 → 40001', code_of(resp) == 40001, json.dumps(resp, ensure_ascii=False))

    resp = api('POST', '/api/login', body={'account': username, 'password': password, 'remember': True})
    token1 = (data_of(resp) or {}).get('token')
    check('登录成功（记住密码→7天）', code_of(resp) == 0 and (data_of(resp) or {}).get('expires_in') == 604800,
          json.dumps(resp, ensure_ascii=False))

    resp = api('POST', '/api/login', body={'account': email, 'password': password})
    check('用邮箱登录（未记住→24h）', code_of(resp) == 0 and (data_of(resp) or {}).get('expires_in') == 86400,
          json.dumps(resp, ensure_ascii=False))

    resp = api('POST', '/api/login', body={'account': username, 'password': 'wrongpass'})
    check('错误密码 → 40101', code_of(resp) == 40101, json.dumps(resp, ensure_ascii=False))

    resp = api('POST', '/api/login', body={'account': '', 'password': password})
    check('空账号 → 40001', code_of(resp) == 40001, json.dumps(resp, ensure_ascii=False))

    resp = api('GET', '/api/user', token=token1)
    u = data_of(resp) or {}
    check('获取当前用户', code_of(resp) == 0 and u.get('username') == username, json.dumps(resp, ensure_ascii=False))

    resp = api('GET', '/api/user')
    check('无 token → 40101', code_of(resp) == 40101, json.dumps(resp, ensure_ascii=False))

    resp = api('GET', '/api/user', token='invalid-token')
    check('无效 token → 40101', code_of(resp) == 40101, json.dumps(resp, ensure_ascii=False))

    # ---------- 星座分析 ----------
    print('========== 2. 星座分析（含真实 AI 调用） ==========')
    resp = api('POST', '/api/constellation', token=token1, body={'birth_date': '1995-10-28'})
    check('星座缺字段 → 40001', code_of(resp) == 40001, json.dumps(resp, ensure_ascii=False))

    resp = api('POST', '/api/constellation', token=token1, body={
        'birth_date': '1950-01-01', 'birth_time': '14:30', 'birth_place': '北京', 'gender': '女',
        'emotion_status': '恋爱', 'occupation': '设计师', 'focus': '事业'})
    check('星座日期越界(1950) → 40001', code_of(resp) == 40001, json.dumps(resp, ensure_ascii=False))

    resp = api('POST', '/api/constellation', body={
        'birth_date': '1995-10-28', 'birth_time': '14:30', 'birth_place': '北京', 'gender': '女',
        'emotion_status': '恋爱', 'occupation': '设计师', 'focus': '事业'})
    check('星座未登录 → 40101', code_of(resp) == 40101, json.dumps(resp, ensure_ascii=False))

    resp = api('POST', '/api/constellation', token=token1, body={
        'birth_date': '1995-10-28', 'birth_time': '14:30', 'birth_place': '北京', 'gender': '女',
        'emotion_status': '恋爱', 'occupation': '设计师', 'focus': '事业与感情'})
    d = data_of(resp) or {}
    r = d.get('report') or {}
    cst_ok = (code_of(resp) == 0 and d.get('zodiac_sign') == '天蝎座'
              and {'zodiac_sign', 'trait', 'fortune', 'lucky_color', 'lucky_number', 'suggestion'}.issubset(r.keys())
              and {'career', 'love', 'health'}.issubset((r.get('fortune') or {}).keys())
              and 1 <= len(r.get('lucky_color') or []) <= 2
              and 1 <= len(r.get('lucky_number') or []) <= 3)
    check('星座分析成功（真实AI，6项报告）', cst_ok, json.dumps(resp, ensure_ascii=False)[:300])
    cst_record_id = d.get('record_id')

    # ---------- 周公解梦 ----------
    print('========== 3. 周公解梦（含真实 AI 调用） ==========')
    resp = api('POST', '/api/dream', token=token1, body={'dream_content': '太短的梦'})
    check('解梦<10字符 → 40001', code_of(resp) == 40001, json.dumps(resp, ensure_ascii=False))

    resp = api('POST', '/api/dream', token=token1, body={
        'dream_content': '我梦到自己在夜晚的湖边散步，水面泛着银光', 'dream_time': '昨晚', 'gender': '女',
        'age_group': '99+', 'occupation': '设计师', 'recent_state': '压力大', 'focus': '事业'})
    check('解梦年龄非法 → 40001', code_of(resp) == 40001, json.dumps(resp, ensure_ascii=False))

    resp = api('POST', '/api/dream', body={
        'dream_content': '我梦到自己在夜晚的湖边散步，水面泛着银光', 'dream_time': '昨晚', 'gender': '女',
        'age_group': '26-35', 'occupation': '设计师', 'recent_state': '压力大', 'focus': '事业'})
    check('解梦未登录 → 40101', code_of(resp) == 40101, json.dumps(resp, ensure_ascii=False))

    resp = api('POST', '/api/dream', token=token1, body={
        'dream_content': '我梦到自己在夜晚的湖边散步，水面泛着银光，感觉特别平静', 'dream_time': '昨晚', 'gender': '女',
        'age_group': '26-35', 'occupation': '设计师', 'recent_state': '压力大', 'focus': '事业'})
    d = data_of(resp) or {}
    r = d.get('report') or {}
    dream_ok = (code_of(resp) == 0
                and {'meaning', 'interpretation', 'suggestions', 'evaluation'}.issubset(r.keys())
                and {'career', 'love', 'health'}.issubset((r.get('interpretation') or {}).keys())
                and 3 <= len(r.get('suggestions') or []) <= 5
                and r.get('evaluation') in ('好梦', '普通', '需要注意'))
    check('解梦成功（真实AI，4项报告）', dream_ok, json.dumps(resp, ensure_ascii=False)[:300])
    dream_record_id = d.get('record_id')

    # ---------- 历史记录 ----------
    print('========== 4. 历史记录（列表/筛选/分页/详情/删除/隔离） ==========')
    resp = api('GET', '/api/history', token=token1)
    d = data_of(resp) or {}
    check('历史列表（含星座+解梦）', code_of(resp) == 0 and d.get('total') == 2, json.dumps(resp, ensure_ascii=False))

    resp = api('GET', '/api/history?type=constellation', token=token1)
    d = data_of(resp) or {}
    check('历史筛选星座', code_of(resp) == 0 and d.get('total') == 1, json.dumps(resp, ensure_ascii=False))

    resp = api('GET', '/api/history?page=1&page_size=1', token=token1)
    d = data_of(resp) or {}
    check('历史分页', code_of(resp) == 0 and d.get('total_pages') == 2 and len(d.get('records') or []) == 1,
          json.dumps(resp, ensure_ascii=False))

    resp = api('GET', '/api/history/%s' % cst_record_id, token=token1)
    check('星座详情', code_of(resp) == 0 and (data_of(resp) or {}).get('type') == 'constellation',
          json.dumps(resp, ensure_ascii=False)[:200])

    resp = api('GET', '/api/history/%s' % dream_record_id, token=token1)
    check('解梦详情', code_of(resp) == 0 and (data_of(resp) or {}).get('type') == 'dream',
          json.dumps(resp, ensure_ascii=False)[:200])

    resp = api('GET', '/api/history/99999999', token=token1)
    check('详情不存在 → 40401', code_of(resp) == 40401, json.dumps(resp, ensure_ascii=False))

    # 数据隔离
    api('POST', '/api/register', body={'username': othername, 'password': '123456', 'email': othername + '@example.com'})
    resp = api('POST', '/api/login', body={'account': othername, 'password': '123456'})
    token2 = (data_of(resp) or {}).get('token')
    resp = api('GET', '/api/history/%s' % cst_record_id, token=token2)
    check('数据隔离（他人记录 → 40301）', code_of(resp) == 40301, json.dumps(resp, ensure_ascii=False))

    # 删除
    resp = api('DELETE', '/api/history/%s' % cst_record_id, token=token1)
    check('删除星座记录', code_of(resp) == 0, json.dumps(resp, ensure_ascii=False))

    resp = api('GET', '/api/history/%s' % cst_record_id, token=token1)
    check('删除后详情 → 40401', code_of(resp) == 40401, json.dumps(resp, ensure_ascii=False))

    resp = api('DELETE', '/api/history/%s' % dream_record_id, token=token1)
    check('删除解梦记录', code_of(resp) == 0, json.dumps(resp, ensure_ascii=False))

    # ---------- 退出登录 ----------
    print('========== 5. 退出登录 ==========')
    resp = api('POST', '/api/logout', token=token1)
    check('退出登录成功', code_of(resp) == 0, json.dumps(resp, ensure_ascii=False))

    resp = api('GET', '/api/user', token=token1)
    check('退出后 token 失效 → 40101', code_of(resp) == 40101, json.dumps(resp, ensure_ascii=False))

    # ---------- 汇总 ----------
    print()
    print('========== 测试汇总 ==========')
    print('PASS: %d, FAIL: %d' % (PASS, FAIL))
    if FAIL_DETAILS:
        print('失败项:')
        for name, detail in FAIL_DETAILS:
            print('  - %s | %s' % (name, detail[:200]))
    return 0 if FAIL == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
