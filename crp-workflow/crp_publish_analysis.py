#!/usr/bin/env python3

import requests
import json
from datetime import datetime
import re
from urllib.parse import urljoin


class CRPPublishInspector:
    def __init__(self):
        self.base_url = "https://crp.uniontech.com"
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Content-Type": "application/json",
                "Accept": "application/json, text/plain, */*",
                "Origin": self.base_url,
                "Referer": self.base_url + "/",
            }
        )

        # 发布主题相关的可能API端点
        self.publish_apis = [
            # 项目发布相关
            "/api/publish/project",
            "/api/publish/themes",
            "/api/publish/list",
            "/api/publish/detail",
            "/api/publish/create",
            "/api/publish/update",
            "/api/publish/delete",
            # 版本发布
            "/api/release",
            "/api/release/list",
            "/api/release/create",
            "/api/release/project",
            "/api/release/version",
            # 项目管理
            "/api/project",
            "/api/project/list",
            "/api/project/detail",
            "/api/project/create",
            "/api/project/update",
            "/api/project/delete",
            "/api/project/snipe",
            "/api/project/2500u1",
            # 主题管理
            "/api/theme",
            "/api/theme/list",
            "/api/theme/detail",
            "/api/theme/publish",
            # 版本管理
            "/api/version",
            "/api/version/list",
            "/api/version/create",
            # 发布流程
            "/api/publish/flow",
            "/api/publish/status",
            "/api/publish/audit",
            # 特定项目
            "/api/project/snipe/2500u1",
            "/api/publish/snipe/2500u1",
            "/api/release/snipe/2500u1",
            # 构建相关
            "/api/build",
            "/api/build/list",
            "/api/build/project",
            # 包管理
            "/api/package",
            "/api/package/list",
            "/api/package/project",
            # 发布记录
            "/api/history",
            "/api/history/list",
            "/api/history/publish",
        ]

        # 可能的查询参数
        self.query_params = [
            {"keyword": "snipe"},
            {"keyword": "2500u1"},
            {"project": "snipe"},
            {"project": "2500u1"},
            {"name": "snipe/2500u1"},
            {"filter": "snipe"},
            {"filter": "2500u1"},
        ]

    def login(self, username, password):
        """登录系统"""
        login_apis = [
            "/api/login",
            "/auth/login",
            "/api/auth/login",
            "/user/login",
            "/login",
        ]

        login_formats = [
            {"username": username, "password": password},
            {"u": username, "p": password},
            {"account": username, "password": password},
            {"name": username, "password": password},
            {"loginName": username, "password": password},
        ]

        for login_api in login_apis:
            login_url = urljoin(self.base_url, login_api)

            for login_data in login_formats:
                try:
                    print(f"尝试登录: {login_url}")
                    response = self.session.post(login_url, json=login_data, timeout=10)

                    print(f"登录请求: {response.status_code}")
                    print(f"响应头: {dict(response.headers)}")

                    if response.status_code == 200:
                        try:
                            result = response.json()
                            print(
                                f"登录响应: {json.dumps(result, indent=2, ensure_ascii=False)}"
                            )

                            # 检查是否成功
                            if (
                                result.get("success")
                                or result.get("code") == 0
                                or result.get("status") == "success"
                                or "token" in result.get("data", {})
                                or "token" in result
                            ):
                                print("✓ 登录成功")

                                # 尝试获取token
                                if "token" in result.get("data", {}):
                                    token = result["data"]["token"]
                                    self.session.headers["Authorization"] = (
                                        f"Bearer {token}"
                                    )
                                    print(
                                        f"已设置 Authorization: Bearer {token[:20]}..."
                                    )
                                elif "token" in result:
                                    token = result["token"]
                                    self.session.headers["Authorization"] = (
                                        f"Bearer {token}"
                                    )
                                    print(
                                        f"已设置 Authorization: Bearer {token[:20]}..."
                                    )

                                # 保存 Cookie
                                print(f"Cookies: {self.session.cookies}")

                                return True
                        except Exception as e:
                            print(f"解析响应失败: {e}")

                    # 如果是302重定向，可能是登录成功
                    elif response.status_code in [302, 301]:
                        print(f"重定向到: {response.headers.get('Location')}")
                        if len(self.session.cookies) > 0:
                            print("✓ 可能登录成功（Cookie已设置）")
                            return True

                except Exception as e:
                    print(f"登录出错: {e}")
                    continue

        print("✗ 所有登录尝试均失败")
        return False

    def test_api_endpoint(self, endpoint, method="GET", params=None, data=None):
        """测试单个API端点"""
        url = urljoin(self.base_url, endpoint)

        try:
            if params:
                response = self.session.request(
                    method, url, params=params, json=data, timeout=5
                )
            else:
                response = self.session.request(method, url, json=data, timeout=5)

            api_info = {
                "endpoint": endpoint,
                "method": method,
                "url": url,
                "status_code": response.status_code,
                "success": response.status_code < 400,
                "params": params,
            }

            # 尝试解析响应
            try:
                api_info["response"] = response.json()
            except:
                api_info["response_text"] = response.text[:500]

            # 记录响应头
            api_info["headers"] = dict(response.headers)

            return api_info

        except Exception as e:
            return {
                "endpoint": endpoint,
                "method": method,
                "error": str(e),
                "params": params,
            }

    def search_publish_apis(self):
        """搜索发布主题相关的API"""
        print("=" * 80)
        print("搜索发布主题相关接口")
        print("=" * 80)
        print()

        all_results = []

        # 1. 测试基础端点
        print("阶段 1: 测试基础发布相关端点")
        print("-" * 80)
        for i, endpoint in enumerate(self.publish_apis, 1):
            print(f"[{i}/{len(self.publish_apis)}] 测试: {endpoint}")

            # 尝试 GET
            result = self.test_api_endpoint(endpoint, "GET")
            all_results.append(result)

            if result.get("status_code") == 200:
                print(f"  ✓ GET 成功: {result['status_code']}")
                if "response" in result and isinstance(result["response"], dict):
                    print(f"    响应字段: {list(result['response'].keys())}")
            elif "error" in result:
                print(f"  ✗ 错误: {result['error']}")
            else:
                print(f"  ✗ 状态码: {result.get('status_code', 'N/A')}")

            # 只有 GET 失败才尝试 POST
            if not result.get("success"):
                post_result = self.test_api_endpoint(endpoint, "POST")
                all_results.append(post_result)

                if post_result.get("status_code") == 200:
                    print(f"  ✓ POST 成功: {post_result['status_code']}")

            print()

        # 2. 测试带查询参数的端点
        print("阶段 2: 测试带查询参数的端点")
        print("-" * 80)

        base_endpoints = [
            "/api/project",
            "/api/publish",
            "/api/release",
            "/api/theme",
            "/api/list",
        ]

        for endpoint in base_endpoints:
            for params in self.query_params:
                print(f"测试: {endpoint} 参数: {params}")

                result = self.test_api_endpoint(endpoint, "GET", params=params)
                all_results.append(result)

                if result.get("status_code") == 200:
                    print(f"  ✓ 成功: {result['status_code']}")

                    # 分析响应中是否包含 snipe/2500u1 相关内容
                    if "response" in result and isinstance(result["response"], dict):
                        response_text = json.dumps(result["response"]).lower()
                        if "snipe" in response_text or "2500u1" in response_text:
                            print(f"  ⭐ 发现相关内容！")
                            print(
                                f"    响应: {json.dumps(result['response'], indent=2, ensure_ascii=False)[:1000]}"
                            )
                elif "error" in result:
                    print(f"  ✗ 错误: {result['error']}")

                print()

        return all_results

    def analyze_snipe_2500u1(self, results):
        """分析 snipe/2500u1 相关内容"""
        print("=" * 80)
        print("分析 snipe/2500u1 项目")
        print("=" * 80)
        print()

        related_results = []

        for result in results:
            # 检查端点是否相关
            endpoint = result.get("endpoint", "").lower()

            is_related = (
                "snipe" in endpoint
                or "2500u1" in endpoint
                or ("project" in endpoint and result.get("success"))
                or ("publish" in endpoint and result.get("success"))
                or ("release" in endpoint and result.get("success"))
            )

            if is_related and result.get("success"):
                # 检查响应内容
                response = result.get("response")
                if response:
                    response_str = json.dumps(response).lower()
                    if "snipe" in response_str or "2500u1" in response_str:
                        related_results.append(result)
                        print(f"找到相关接口: {result['method']} {result['endpoint']}")
                        print(f"状态码: {result['status_code']}")
                        print(
                            f"响应内容: {json.dumps(response, indent=2, ensure_ascii=False)[:1000]}"
                        )
                        print("-" * 80)

        return related_results

    def generate_report(self, all_results, related_results):
        """生成分析报告"""
        report = []

        report.append("# CRP 发布主题接口分析报告")
        report.append(f"\n生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append("\n## 概述")
        report.append(f"- 共检查 {len(all_results)} 个端点")
        report.append(f"- 成功: {sum(1 for r in all_results if r.get('success'))} 个")
        report.append(f"- 发现 snipe/2500u1 相关: {len(related_results)} 个")

        report.append("\n## 可用的发布相关接口\n")

        successful_apis = [r for r in all_results if r.get("success")]
        for api in successful_apis[:20]:  # 只显示前20个
            report.append(f"### {api['method']} {api['endpoint']}")
            report.append(f"- **URL**: {api['url']}")
            report.append(f"- **状态码**: {api['status_code']}")

            if "params" in api and api["params"]:
                report.append(f"- **查询参数**: {api['params']}")

            if "response" in api:
                resp = api["response"]
                if isinstance(resp, dict):
                    report.append(f"- **响应结构**: `{list(resp.keys())}`")

                    # 尝试提取列表数据
                    if "list" in resp:
                        total = resp.get("total", len(resp.get("list", [])))
                        report.append(f"- **数据量**: {total} 条")

                        if "data" in resp or "list" in resp:
                            data = resp.get("data", resp.get("list", []))
                            if isinstance(data, list) and len(data) > 0:
                                report.append(
                                    f"- **示例数据**: {json.dumps(data[0], indent=2, ensure_ascii=False)[:300]}"
                                )

            report.append("")

        report.append("\n## snipe/2500u1 相关内容\n")

        if related_results:
            for i, result in enumerate(related_results, 1):
                report.append(f"{i}. {result['method']} {result['endpoint']}")
                report.append(f"   - URL: {result['url']}")
                report.append(f"   - 状态码: {result['status_code']}")

                if "params" in result and result["params"]:
                    report.append(f"   - 参数: {result['params']}")

                if "response" in result:
                    report.append(
                        f"   - 响应: ```json\n{json.dumps(result['response'], indent=2, ensure_ascii=False)[:800]}\n```"
                    )

                report.append("")
        else:
            report.append("未直接找到 snipe/2500u1 相关内容，可能需要：")
            report.append("- 检查项目列表接口")
            report.append("- 使用特定的项目ID查询")
            report.append("- 检查发布历史接口")

        return "\n".join(report)


def main():
    from urllib.parse import urljoin

    inspector = CRPPublishInspector()

    print("=" * 80)
    print("CRP 发布主题接口分析工具")
    print("=" * 80)
    print()

    # 询问是否登录
    use_login = input("是否使用凭据登录？(yes/no): ").strip().lower()

    if use_login == "yes":
        print("\n警告：此操作将使用提供的凭据登录系统")
        print("用户名: ut000702")
        print("密码: a6574917/*- (已脱敏)")
        print()

        confirm = input("确认登录？(yes/no): ").strip().lower()

        if confirm == "yes":
            print("\n尝试登录...")
            login_success = inspector.login("ut000702", "a6574917/*-")

            if not login_success:
                print("登录失败，将尝试未登录状态查询")
            else:
                print("登录成功，继续查询接口")
        else:
            print("取消登录，将尝试未登录状态查询")

    print()
    print("=" * 80)
    print("开始查询发布主题相关接口")
    print("=" * 80)
    print()

    # 搜索接口
    all_results = inspector.search_publish_apis()

    print()
    print("=" * 80)
    print("分析 snipe/2500u1 相关内容")
    print("=" * 80)
    print()

    related_results = inspector.analyze_snipe_2500u1(all_results)

    # 生成报告
    report = inspector.generate_report(all_results, related_results)

    # 保存报告
    report_file = "crp_publish_analysis.md"
    with open(report_file, "w", encoding="utf-8") as f:
        f.write(report)

    # 保存详细结果
    results_file = "crp_publish_results.json"
    with open(results_file, "w", encoding="utf-8") as f:
        json.dump(all_results, f, indent=2, ensure_ascii=False)

    print()
    print("=" * 80)
    print("分析完成！")
    print("=" * 80)
    print(f"报告已保存到: {report_file}")
    print(f"详细结果已保存到: {results_file}")
    print(f"共检查 {len(all_results)} 个端点")
    print(f"发现相关结果: {len(related_results)} 个")


if __name__ == "__main__":
    main()
