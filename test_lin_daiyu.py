"""
林黛玉Agent接口测试示例

运行方式:
1. 启动服务器: uvicorn main:app --reload
2. 获取Token后，运行此脚本: python docs/lin_daiyu_api_test.py
"""

import requests
import json

BASE_URL = "http://localhost:8000"
TOKEN = "your_jwt_token_here"

HEADERS = {
    "Authorization": f"Bearer {TOKEN}",
    "Content-Type": "application/json"
}


def test_chat():
    print("\n" + "=" * 50)
    print("测试1: 林黛玉聊天接口")
    print("=" * 50)
    
    url = f"{BASE_URL}/ai/lin-daiyu/chat"
    payload = {
        "user_input": "我今天考试没考好，心情很糟糕",
        "session_id": "test_session_001"
    }
    
    response = requests.post(url, headers=HEADERS, json=payload)
    print(f"请求: {json.dumps(payload, ensure_ascii=False)}")
    print(f"响应: {json.dumps(response.json(), ensure_ascii=False, indent=2)}")


def test_flying_flower():
    print("\n" + "=" * 50)
    print("测试2: 飞花令接口")
    print("=" * 50)
    
    url = f"{BASE_URL}/ai/lin-daiyu/flying-flower"
    payload = {"char": "花", "user_line": "花谢花飞花满天"}
    
    response = requests.post(url, headers=HEADERS, json=payload)
    print(f"请求: {json.dumps(payload, ensure_ascii=False)}")
    print(f"响应: {json.dumps(response.json(), ensure_ascii=False, indent=2)}")


def test_couplet():
    print("\n" + "=" * 50)
    print("测试3: 对联接口")
    print("=" * 50)
    
    url = f"{BASE_URL}/ai/lin-daiyu/couplet"
    payload = {"upper": "春回大地"}
    
    response = requests.post(url, headers=HEADERS, json=payload)
    print(f"请求: {json.dumps(payload, ensure_ascii=False)}")
    print(f"响应: {json.dumps(response.json(), ensure_ascii=False, indent=2)}")


def test_essay_critique():
    print("\n" + "=" * 50)
    print("测试4: 作文点评接口")
    print("=" * 50)
    
    url = f"{BASE_URL}/ai/lin-daiyu/essay-critique"
    essay = "春天来了，大地苏醒。公园里的花儿开了，有红的、有黄的。小鸟在枝头歌唱。春天是一个美好的季节。"
    payload = {"essay": essay}
    
    response = requests.post(url, headers=HEADERS, json=payload)
    print(f"响应: {json.dumps(response.json(), ensure_ascii=False, indent=2)}")


def test_literature_analysis():
    print("\n" + "=" * 50)
    print("测试5: 文学作品分析接口")
    print("=" * 50)
    
    url = f"{BASE_URL}/ai/lin-daiyu/literature-analysis"
    payload = {"title": "红楼梦"}
    
    response = requests.post(url, headers=HEADERS, json=payload)
    print(f"响应: {json.dumps(response.json(), ensure_ascii=False, indent=2)}")


if __name__ == "__main__":
    print("林黛玉Agent接口测试")
    try:
        test_chat()
        test_flying_flower()
        test_couplet()
        test_essay_critique()
        test_literature_analysis()
        print("\n测试完成!")
    except Exception as e:
        print(f"错误: {str(e)}")
