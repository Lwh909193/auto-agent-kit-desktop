# -*- coding: utf-8 -*-
"""测试搜索 API"""
import json, urllib.request, urllib.parse

# 测试搜索 API
params = urllib.parse.urlencode({'q': 'Python教程', 'limit': 3})
url = 'http://127.0.0.1:8456/api/search/query?' + params
req = urllib.request.Request(url)
with urllib.request.urlopen(req, timeout=10) as resp:
    data = json.loads(resp.read().decode('utf-8'))
print('搜索API测试:')
print('  结果数:', data['total'])
print('  引擎:', data['engines'])
for r in data['results'][:3]:
    print('  - [%s] %s' % (r['engine'], r['title'][:50]))
print()

# 测试状态
url = 'http://127.0.0.1:8456/api/search/status'
req = urllib.request.Request(url)
with urllib.request.urlopen(req, timeout=5) as resp:
    data = json.loads(resp.read().decode('utf-8'))
print('SearXNG状态:', '在线' if data['online'] else '离线')
print('  引擎:', data.get('engines', []))
