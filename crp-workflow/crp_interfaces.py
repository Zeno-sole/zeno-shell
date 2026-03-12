#!/usr/bin/env python3

import requests
import json
from urllib.parse import urljoin
import re
from datetime import datetime


class CRPInspector:
    def __init__(self):
        self.base_url = "https://crp.uniontech.com"
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36",
                "Content-Type": "application/json",
                "Accept": "application/json, text/plain, */*",
            }
        )
        self.captured_api = []

    def explore_app_structure(self):
        """探索应用结构，找到可能的API端点"""
        app_apis = [
            # 基础API
            "/api/list",
            "/api/notice",
            "/api/activities",
            "/api/401",
            "/api/403",
            # 图表数据
            "/chart",
            "/chart/visit",
            "/chart/tags",
            # 文件管理
            "/file/folder",
            "/file",
            # 论坛
            "/forum/category",
            "/forum/thread/1",
            "/forum/1",
            # 图片管理
            "/img/cat",
            "/img",
            # 菜单
            "/menus",
            # 地理
            "/geo/province",
            "/geo/310000",
            # 日志
            "/log",
        ]
        return app_apis

    def test_api(self, endpoint):
        """测试单个API端点"""
        url = urljoin(self.base_url, endpoint)

        try:
            # 根据不同方法尝试
            methods_to_try = ["GET", "POST", "PUT", "DELETE"]
            results = []

            for method in methods_to_try:
                try:
                    response = self.session.request(method, url, timeout=5)

                    api_info = {
                        "endpoint": endpoint,
                        "method": method,
                        "status_code": response.status_code,
                        "url": url,
                        "success": response.status_code < 400,
                    }

                    # 尝试解析响应
                    try:
                        api_info["response"] = response.json()
                    except:
                        api_info["response_text"] = response.text[:200]

                    # 获取响应头
                    api_info["headers"] = dict(response.headers)

                    results.append(api_info)

                    # 如果成功，不再尝试其他方法
                    if response.status_code < 400:
                        break

                except requests.exceptions.RequestException as e:
                    results.append(
                        {
                            "endpoint": endpoint,
                            "method": method,
                            "error": str(e),
                        }
                    )

            return results

        except Exception as e:
            return [{"endpoint": endpoint, "error": str(e)}]

    def inspect_apis(self):
        """批量检查API端点"""
        print("=" * 80)
        print("CRP 接口检查工具")
        print("=" * 80)
        print(f"开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print()

        # 获取应用结构
        app_apis = self.explore_app_structure()
        print(f"发现 {len(app_apis)} 个潜在API端点")
        print()

        # 逐个测试
        all_results = []
        for i, endpoint in enumerate(app_apis, 1):
            print(f"[{i}/{len(app_apis)}] 检查: {endpoint}")
            results = self.test_api(endpoint)
            all_results.extend(results)

            # 打印结果摘要
            for result in results:
                if "status_code" in result:
                    status_icon = "✓" if result["success"] else "✗"
                    print(
                        f"  {status_icon} {result['method']}: {result['status_code']}"
                    )
                    if result["success"] and "response" in result:
                        resp = result["response"]
                        if isinstance(resp, dict):
                            keys = list(resp.keys())
                            print(f"      响应字段: {keys}")
                elif "error" in result:
                    print(f"  ⚠ {result['method']}: {result['error']}")
            print()

        return all_results

    def generate_api_doc(self, results):
        """生成API文档"""
        doc = []
        doc.append("# CRP API 接口文档")
        doc.append(f"\n生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        doc.append("\n## 接口列表\n")

        # 按成功状态分组
        successful = []
        failed = []

        for result in results:
            if result.get("success"):
                successful.append(result)
            elif "status_code" in result:
                failed.append(result)

        if successful:
            doc.append("### 可用接口\n")
            for api in successful:
                doc.append(f"#### {api['method']} {api['endpoint']}")
                doc.append(f"- **URL**: {api['url']}")
                doc.append(f"- **状态码**: {api['status_code']}")
                doc.append(
                    f"- **Content-Type**: {api['headers'].get('content-type', 'N/A')}"
                )

                if "response" in api:
                    doc.append(
                        f"- **响应示例**:\n```json\n{json.dumps(api['response'], indent=2, ensure_ascii=False)[:500]}\n```"
                    )

                doc.append("")

        if failed:
            doc.append("\n### 不可用接口\n")
            for api in failed:
                doc.append(f"- {api['method']} {api['endpoint']}: {api['status_code']}")

        return "\n".join(doc)

    def extract_js_apis(self):
        """从页面JavaScript中提取可能的API"""
        try:
            # 获取主页
            response = self.session.get(self.base_url)

            # 提取script标签中的URL模式
            patterns = [
                r'["\']/(api/[a-zA-Z0-9/_-]+)["\']',
                r'["\']/(chart/[a-zA-Z0-9/_-]+)["\']',
                r'["\']/(file/[a-zA-Z0-9/_-]+)["\']',
                r'["\']/(forum/[a-zA-Z0-9/_-]+)["\']',
                r'["\']/(img/[a-zA-Z0-9/_-]+)["\']',
                r'["\']/(geo/[a-zA-Z0-9/_-]+)["\']',
            ]

            found_apis = set()
            for pattern in patterns:
                matches = re.findall(pattern, response.text)
                found_apis.update(matches)

            return list(found_apis)

        except Exception as e:
            print(f"提取JS API失败: {e}")
            return []


def main():
    # 检查用户是否同意使用凭据
    print("=" * 80)
    print("警告：此脚本将使用提供的凭据访问 CRP 系统")
    print("=" * 80)
    print()
    print("用户名: ut000702")
    print("密码: a6574917/*- (已脱敏)")
    print()

    # 询问用户确认
    confirm = input("是否继续？(yes/no): ").strip().lower()

    if confirm != "yes":
        print("操作已取消")
        return

    inspector = CRPInspector()

    # 检查API
    results = inspector.inspect_apis()

    # 生成文档
    doc = inspector.generate_api_doc(results)

    # 保存文档
    with open("crp_api_doc.md", "w", encoding="utf-8") as f:
        f.write(doc)

    print("=" * 80)
    print(f"检查完成！API文档已保存到: crp_api_doc.md")
    print("=" * 80)

    # 保存详细结果
    with open("crp_api_results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    print(f"详细结果已保存到: crp_api_results.json")
    print(f"共检查 {len(results)} 个请求")

    # 统计
    successful = sum(1 for r in results if r.get("success"))
    print(f"成功: {successful} 个")
    print(f"失败: {len(results) - successful} 个")


if __name__ == "__main__":
    main()
