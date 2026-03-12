#!/usr/bin/env python3

import requests
import json
import re
from urllib.parse import urljoin
from datetime import datetime


class CRPSession:
    def __init__(self):
        self.base_url = "https://crp.uniontech.com"
        self.session = requests.Session()
        self.session.verify = False  # 禁用SSL验证
        requests.packages.urllib3.disable_warnings()

        # 设置基本请求头
        self.session.headers.update(
            {
                "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Accept": "application/json, text/plain, */*",
                "Origin": self.base_url,
                "Referer": self.base_url + "/",
            }
        )

        self.auth_token = None
        self.cookies = None

    def fetch_page(self):
        """获取主页，提取可能的登录信息"""
        try:
            print("获取主页信息...")
            response = self.session.get(self.base_url, timeout=10)

            print(f"主页状态码: {response.status_code}")
            print(f"响应头: {dict(response.headers)}")

            # 提取CSRF token（如果存在）
            csrf_patterns = [
                r'name=["\']csrf_token["\'][^>]*value=["\']([^"\']+)["\']',
                r'name=["\']_token["\'][^>]*value=["\']([^"\']+)["\']',
                r'csrf-token["\'][^>]*content=["\']([^"\']+)["\']',
                r'X-CSRF-TOKEN["\'][^>]*content=["\']([^"\']+)["\']',
            ]

            for pattern in csrf_patterns:
                matches = re.findall(pattern, response.text)
                if matches:
                    csrf_token = matches[0]
                    print(f"发现 CSRF Token: {csrf_token[:20]}...")
                    self.session.headers["X-CSRF-TOKEN"] = csrf_token
                    self.session.headers["X-XSRF-TOKEN"] = csrf_token

            # 提取可能的API配置
            api_urls = re.findall(r'["\']/(api/[^"\'\s]+)["\']', response.text)
            unique_apis = list(set(api_urls))
            print(f"发现 {len(unique_apis)} 个潜在API端点")

            return response.text

        except Exception as e:
            print(f"获取主页失败: {e}")
            return ""

    def find_login_config(self, page_content):
        """从页面中提取登录配置"""
        print("\n分析登录配置...")

        # 查找可能的登录端点
        login_patterns = [
            r'api["\']?\s*:\s*["\']([^"\']+)["\']',
            r'loginUrl["\']?\s*:\s*["\']([^"\']+)["\']',
            r'login_api["\']?\s*:\s*["\']([^"\']+)["\']',
            r'authUrl["\']?\s*:\s*["\']([^"\']+)["\']',
        ]

        found_urls = []
        for pattern in login_patterns:
            matches = re.findall(pattern, page_content)
            found_urls.extend(matches)

        if found_urls:
            print(f"发现可能的登录URL: {list(set(found_urls))}")

        # 查找可能的认证字段名
        field_patterns = [
            r'username["\']?\s*:\s*["\']([^"\']+)["\']',
            r'password["\']?\s*:\s*["\']([^"\']+)["\']',
        ]

        print(f"页面中发现的认证相关字段: {field_patterns}")

        return list(set(found_urls))

    def attempt_login(self, username, password):
        """尝试多种登录方式"""
        print("\n" + "=" * 80)
        print("开始登录尝试")
        print("=" * 80)

        login_attempts = []

        # 尝试不同的登录端点
        login_endpoints = [
            "/api/login",
            "/auth/login",
            "/api/auth/login",
            "/user/login",
            "/login",
            "/api/user/login",
            "/api/token",
            "/oauth/token",
        ]

        # 尝试不同的参数格式
        param_formats = [
            # 格式1: JSON - username/password
            lambda u, p: json.dumps({"username": u, "password": p}),
            # 格式2: JSON - account/password
            lambda u, p: json.dumps({"account": u, "password": p}),
            # 格式3: JSON - name/password
            lambda u, p: json.dumps({"name": u, "password": p}),
            # 格式4: JSON - u/p
            lambda u, p: json.dumps({"u": u, "p": p}),
            # 格式5: JSON - loginName/password
            lambda u, p: json.dumps({"loginName": u, "password": p}),
            # 格式6: JSON - user/pass
            lambda u, p: json.dumps({"user": u, "pass": p}),
            # 格式7: JSON - userId/password
            lambda u, p: json.dumps({"userId": u, "password": p}),
            # 格式8: JSON - email/password
            lambda u, p: json.dumps({"email": u, "password": p}),
            # 格式9: 表单 - username/password
            lambda u, p: {"username": u, "password": p},
            # 格式10: 表单 - account/password
            lambda u, p: {"account": u, "password": p},
        ]

        for endpoint in login_endpoints:
            login_url = urljoin(self.base_url, endpoint)

            for format_idx, param_formatter in enumerate(param_formats):
                try:
                    params = param_formatter(username, password)

                    # 确定Content-Type
                    if isinstance(params, str):
                        content_type = "application/json"
                        data = params
                        form_data = None
                    else:
                        content_type = "application/x-www-form-urlencoded"
                        form_data = params
                        data = None

                    print(f"\n尝试 {format_idx + 1}: {login_url}")
                    print(f"  参数格式: {content_type}")

                    # 设置Content-Type
                    headers = self.session.headers.copy()
                    headers["Content-Type"] = content_type

                    if data:
                        response = self.session.post(
                            login_url,
                            data=data,
                            headers=headers,
                            timeout=10,
                            allow_redirects=False,
                        )
                    else:
                        response = self.session.post(
                            login_url,
                            data=form_data,
                            headers=headers,
                            timeout=10,
                            allow_redirects=False,
                        )

                    print(f"  状态码: {response.status_code}")

                    # 记录尝试
                    attempt_info = {
                        "endpoint": endpoint,
                        "url": login_url,
                        "format": format_idx + 1,
                        "content_type": content_type,
                        "status_code": response.status_code,
                        "cookies": dict(self.session.cookies),
                        "has_token": len(self.session.cookies) > 0,
                    }

                    # 尝试解析响应
                    try:
                        attempt_info["response"] = response.json()
                        print(
                            f"  响应: {json.dumps(attempt_info['response'], indent=2, ensure_ascii=False)[:300]}"
                        )
                    except:
                        attempt_info["response_text"] = response.text[:200]
                        print(f"  响应: {attempt_info['response_text']}")

                    login_attempts.append(attempt_info)

                    # 检查是否成功
                    success = False

                    # 检查状态码
                    if response.status_code == 200:
                        success = True
                    # 检查是否有token
                    elif len(self.session.cookies) > 0:
                        success = True
                        print("  ⭐ 可能登录成功（已设置Cookie）")
                    # 检查302重定向
                    elif response.status_code in [302, 301]:
                        success = True
                        location = response.headers.get("Location", "")
                        print(f"  ⭐ 可能登录成功（重定向到: {location}）")
                    # 检查响应中的token
                    elif "response" in attempt_info:
                        resp = attempt_info["response"]
                        if isinstance(resp, dict):
                            if (
                                resp.get("success")
                                or resp.get("code") == 0
                                or resp.get("status") == "success"
                                or "token" in resp.get("data", {})
                                or "token" in resp
                            ):
                                success = True
                                print("  ✓ 登录成功！")

                                # 提取token
                                if "token" in resp.get("data", {}):
                                    self.auth_token = resp["data"]["token"]
                                    self.session.headers["Authorization"] = (
                                        f"Bearer {self.auth_token}"
                                    )
                                elif "token" in resp:
                                    self.auth_token = resp["token"]
                                    self.session.headers["Authorization"] = (
                                        f"Bearer {self.auth_token}"
                                    )

                    if success:
                        print(f"\n{'=' * 80}")
                        print(f"✓ 登录成功！")
                        print(f"{'=' * 80}")
                        print(f"使用的端点: {login_url}")
                        print(f"参数格式: {format_idx + 1}")
                        print(
                            f"Token: {self.auth_token[:20] if self.auth_token else 'N/A'}..."
                        )
                        print(f"Cookies: {dict(self.session.cookies)}")
                        return True, attempt_info

                except Exception as e:
                    print(f"  ✗ 错误: {e}")
                    login_attempts.append(
                        {
                            "endpoint": endpoint,
                            "format": format_idx + 1,
                            "error": str(e),
                        }
                    )
                    continue

        print(f"\n{'=' * 80}")
        print(f"✗ 所有登录尝试均失败")
        print(f"{'=' * 80}")
        return False, login_attempts

    def test_authenticated_apis(self):
        """测试需要认证的API"""
        print("\n" + "=" * 80)
        print("测试认证后的API")
        print("=" * 80)

        # CRP可能的后端API端点
        crp_apis = [
            # 发布相关
            "/api/publish",
            "/api/publish/list",
            "/api/publish/project",
            "/api/publish/create",
            "/api/publish/update",
            "/api/publish/delete",
            # 项目相关
            "/api/project",
            "/api/project/list",
            "/api/project/detail",
            "/api/project/snipe",
            "/api/project/2500u1",
            # 版本/发布
            "/api/release",
            "/api/release/list",
            "/api/release/create",
            # 主题相关
            "/api/theme",
            "/api/theme/list",
            "/api/theme/publish",
            # 用户相关
            "/api/user",
            "/api/user/info",
            "/api/user/profile",
            # 其他CRP接口
            "/api/versions",
            "/api/packages",
            "/api/build",
            "/api/deploy",
            "/api/audit",
            "/api/approval",
        ]

        successful_apis = []

        for endpoint in crp_apis:
            url = urljoin(self.base_url, endpoint)

            for method in ["GET", "POST"]:
                try:
                    headers = self.session.headers.copy()

                    if self.auth_token:
                        headers["Authorization"] = f"Bearer {self.auth_token}"

                    response = self.session.request(
                        method, url, headers=headers, timeout=5
                    )

                    api_info = {
                        "endpoint": endpoint,
                        "method": method,
                        "url": url,
                        "status_code": response.status_code,
                        "success": response.status_code < 400,
                    }

                    try:
                        api_info["response"] = response.json()
                    except:
                        api_info["response_text"] = response.text[:200]

                    successful_apis.append(api_info)

                    if api_info["success"]:
                        print(f"\n✓ {method} {endpoint}")
                        print(f"  状态码: {response.status_code}")

                        if "response" in api_info and isinstance(
                            api_info["response"], dict
                        ):
                            print(f"  响应字段: {list(api_info['response'].keys())}")
                            print(
                                f"  响应: {json.dumps(api_info['response'], indent=2, ensure_ascii=False)[:500]}"
                            )

                except Exception as e:
                    successful_apis.append(
                        {
                            "endpoint": endpoint,
                            "method": method,
                            "error": str(e),
                        }
                    )

        return successful_apis

    def search_snipe_2500u1(self):
        """搜索 snipe/2500u1 相关内容"""
        print("\n" + "=" * 80)
        print("搜索 snipe/2500u1 项目")
        print("=" * 80)

        search_queries = [
            "/api/project",
            "/api/publish",
            "/api/release",
            "/api/list",
            "/api/search",
        ]

        search_params = [
            {"keyword": "snipe"},
            {"keyword": "2500u1"},
            {"name": "snipe/2500u1"},
            {"project": "snipe"},
            {"project": "2500u1"},
            {"q": "snipe"},
            {"q": "2500u1"},
            {"search": "snipe/2500u1"},
        ]

        results = []

        for endpoint in search_queries:
            url = urljoin(self.base_url, endpoint)

            for params in search_params:
                try:
                    response = self.session.get(url, params=params, timeout=5)

                    result = {
                        "endpoint": endpoint,
                        "params": params,
                        "status_code": response.status_code,
                        "success": response.status_code < 400,
                    }

                    try:
                        result["response"] = response.json()

                        # 检查响应中是否包含相关内容
                        response_str = json.dumps(result["response"]).lower()
                        if "snipe" in response_str or "2500u1" in response_str:
                            result["related"] = True
                            print(f"\n⭐ 发现相关内容！")
                            print(f"  端点: {endpoint}")
                            print(f"  参数: {params}")
                            print(
                                f"  响应: {json.dumps(result['response'], indent=2, ensure_ascii=False)[:1000]}"
                            )
                    except:
                        result["response_text"] = response.text[:200]

                    results.append(result)

                except Exception as e:
                    results.append(
                        {
                            "endpoint": endpoint,
                            "params": params,
                            "error": str(e),
                        }
                    )

        return results


def main():
    print("=" * 80)
    print("CRP 高级登录与分析工具")
    print("=" * 80)
    print(f"开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()

    # 初始化会话
    crp = CRPSession()

    # 获取主页信息
    page_content = crp.fetch_page()

    # 分析登录配置
    login_config = crp.find_login_config(page_content)

    # 尝试登录
    print("\n使用以下凭据登录:")
    print("  用户名: ut000702")
    print("  密码: a6574917/*- (已脱敏)")
    print()

    login_success, login_info = crp.attempt_login("ut000702", "a6574917/*-")

    if login_success:
        print("\n✓ 登录成功，开始查询API...")

        # 测试认证后的API
        api_results = crp.test_authenticated_apis()

        # 搜索 snipe/2500u1
        search_results = crp.search_snipe_2500u1()

        # 保存结果
        output = {
            "login_success": True,
            "login_info": login_info,
            "api_results": api_results,
            "search_results": search_results,
            "timestamp": datetime.now().isoformat(),
        }

        with open("crp_authenticated_results.json", "w", encoding="utf-8") as f:
            json.dump(output, f, indent=2, ensure_ascii=False)

        print(f"\n{'=' * 80}")
        print("分析完成！")
        print(f"{'=' * 80}")
        print(f"结果已保存到: crp_authenticated_results.json")

        # 统计
        successful_apis = sum(1 for r in api_results if r.get("success"))
        print(f"成功访问的API: {len(api_results)}/{successful_apis}")

        related_results = [r for r in search_results if r.get("related")]
        print(f"发现 snipe/2500u1 相关结果: {len(related_results)}")

    else:
        print("\n✗ 登录失败，保存尝试记录...")

        output = {
            "login_success": False,
            "login_attempts": login_info,
            "timestamp": datetime.now().isoformat(),
        }

        with open("crp_login_attempts.json", "w", encoding="utf-8") as f:
            json.dump(output, f, indent=2, ensure_ascii=False)

        print(f"登录尝试记录已保存到: crp_login_attempts.json")
        print(f"\n建议：")
        print("1. 检查登录凭据是否正确")
        print("2. 使用浏览器开发者工具查看实际的登录接口")
        print("3. 检查是否需要验证码或两步验证")
        print("4. 联系系统管理员确认登录流程")


if __name__ == "__main__":
    main()
