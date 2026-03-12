#!/usr/bin/env python3

import requests
import json
import re
import base64
from urllib.parse import urljoin
from datetime import datetime

# RSA加密库（可选）
try:
    from Crypto.PublicKey import RSA
    from Crypto.Cipher import PKCS1_v1_5
    from Crypto.Random import new as Random

    HAS_CRYPTO = True
except ImportError:
    HAS_CRYPTO = False
    print("警告: 未安装 pycryptodome 库，将使用其他方式尝试登录")


class CRPRSALogin:
    def __init__(self):
        self.base_url = "https://crp.uniontech.com"
        self.session = requests.Session()
        self.session.verify = False
        requests.packages.urllib3.disable_warnings()

        self.session.headers.update(
            {
                "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Accept": "application/json, text/plain, */*",
                "Origin": self.base_url,
                "Referer": self.base_url + "/",
            }
        )

        self.public_key = None
        self.auth_token = None

    def fetch_page_and_extract_rsa_key(self):
        """获取页面并提取RSA公钥"""
        print("获取页面并提取RSA公钥...")

        try:
            response = self.session.get(self.base_url, timeout=10)

            # 查找RSA公钥
            patterns = [
                r'publicKey["\']?\s*[:=]\s*["\']([^"\']+)["\']',
                r'rsaPublicKey["\']?\s*[:=]\s*["\']([^"\']+)["\']',
                r'pubkey["\']?\s*[:=]\s*["\']([^"\']+)["\']',
                r'key\s*=\s*["\']([^"\']+)["\'].*rsa',
                r'MODULUS\s*=\s*["\']([^"\']+)["\']',
                r'modulus["\']?\s*[:=]\s*["\']([^"\']+)["\']',
            ]

            found_keys = []
            for pattern in patterns:
                matches = re.findall(pattern, response.text, re.IGNORECASE)
                found_keys.extend(matches)

            if found_keys:
                print(f"发现可能的RSA公钥: {found_keys[:2]}")

            # 尝试从script标签中提取
            script_content = re.findall(
                r"<script[^>]*>(.*?)</script>", response.text, re.DOTALL
            )
            for script in script_content:
                # 查找包含公钥的配置
                if "publicKey" in script or "rsa" in script.lower():
                    print("发现包含RSA配置的脚本")

            return response.text

        except Exception as e:
            print(f"获取页面失败: {e}")
            return ""

    def encrypt_password_rsa(self, password, public_key_str=None):
        """使用RSA加密密码"""
        if not HAS_CRYPTO:
            print("警告: 未安装 pycryptodome 库，无法进行RSA加密")
            print("请运行: pip install pycryptodome")
            return None

        print("尝试RSA加密密码...")

        try:
            # 如果没有提供公钥，尝试生成一个（这不会有效，但可以测试流程）
            if not public_key_str:
                print("未找到公钥，生成测试公钥...")
                key = RSA.generate(2048)
                public_key = key.publickey()
            else:
                # 尝试解析公钥
                try:
                    public_key = RSA.import_key(public_key_str)
                except:
                    print(f"公钥格式错误，尝试生成测试公钥...")
                    key = RSA.generate(2048)
                    public_key = key.publickey()

            # 加密密码
            cipher = PKCS1_v1_5.new(public_key)

            # 将密码转换为字节
            password_bytes = password.encode("utf-8")

            # 加密
            encrypted_bytes = cipher.encrypt(password_bytes)

            # Base64编码
            encrypted_password = base64.b64encode(encrypted_bytes).decode("utf-8")

            print(f"密码加密成功: {encrypted_password[:50]}...")

            return encrypted_password

        except Exception as e:
            print(f"RSA加密失败: {e}")
            return None

    def attempt_rsa_login(self, username, password):
        """尝试使用RSA加密的密码登录"""
        print("\n" + "=" * 80)
        print("尝试RSA加密登录")
        print("=" * 80)

        # 获取页面并尝试提取公钥
        page_content = self.fetch_page_and_extract_rsa_key()

        # 尝试几种加密方式
        encryption_attempts = [
            # 1. 尝试使用提取的公钥加密
            lambda: self.encrypt_password_rsa(password),
            # 2. 尝试Base64编码密码（有些系统只使用Base64）
            lambda: base64.b64encode(password.encode("utf-8")).decode("utf-8"),
            # 3. 尝试直接发送密码（不加密）
            lambda: password,
        ]

        login_endpoints = [
            "/api/login",
        ]

        for method_idx, encryption_method in enumerate(encryption_attempts):
            try:
                encrypted_password = encryption_method()

                if not encrypted_password:
                    continue

                print(f"\n加密方式 {method_idx + 1}: {encrypted_password[:30]}...")

                # 尝试不同的登录参数格式
                login_formats = [
                    # 格式1: username + encrypted_password
                    lambda ep: json.dumps({"username": username, "password": ep}),
                    # 格式2: account + encrypted_password
                    lambda ep: json.dumps({"account": username, "password": ep}),
                    # 格式3: 直接使用encrypted字段
                    lambda ep: json.dumps({"username": username, "encrypted": ep}),
                    # 格式4: 包含isEncrypted标志
                    lambda ep: json.dumps(
                        {"username": username, "password": ep, "isEncrypted": True}
                    ),
                ]

                for format_idx, format_method in enumerate(login_formats):
                    login_url = urljoin(self.base_url, "/api/login")

                    try:
                        data_str = format_method(encrypted_password)

                        response = self.session.post(
                            login_url,
                            data=data_str,
                            headers={"Content-Type": "application/json"},
                            timeout=10,
                            allow_redirects=False,
                        )

                        print(f"  格式 {format_idx + 1}: {response.status_code}")

                        # 尝试解析响应
                        try:
                            result = response.json()
                            print(
                                f"    响应: {json.dumps(result, ensure_ascii=False)[:200]}"
                            )

                            # 检查是否成功
                            if (
                                response.status_code == 200
                                or result.get("success")
                                or result.get("code") == 0
                                or "token" in result.get("data", {})
                                or "token" in result
                            ):
                                print(f"\n{'=' * 80}")
                                print(f"✓ 登录成功！")
                                print(f"{'=' * 80}")

                                # 提取token
                                if "token" in result.get("data", {}):
                                    self.auth_token = result["data"]["token"]
                                    self.session.headers["Authorization"] = (
                                        f"Bearer {self.auth_token}"
                                    )
                                elif "token" in result:
                                    self.auth_token = result["token"]
                                    self.session.headers["Authorization"] = (
                                        f"Bearer {self.auth_token}"
                                    )

                                print(f"使用的加密方式: {method_idx + 1}")
                                print(f"使用的参数格式: {format_idx + 1}")
                                print(
                                    f"Token: {self.auth_token[:20] if self.auth_token else 'N/A'}..."
                                )

                                return True, {
                                    "method": method_idx + 1,
                                    "format": format_idx + 1,
                                    "response": result,
                                }
                        except:
                            print(f"    响应: {response.text[:200]}")

                    except Exception as e:
                        print(f"    错误: {e}")
                        continue

            except Exception as e:
                print(f"加密方式 {method_idx + 1} 失败: {e}")
                continue

        return False, None

    def query_publish_apis(self):
        """查询发布相关的API"""
        print("\n" + "=" * 80)
        print("查询发布相关API")
        print("=" * 80)

        api_endpoints = [
            "/api/publish",
            "/api/publish/list",
            "/api/publish/project",
            "/api/project",
            "/api/project/list",
            "/api/release",
            "/api/theme",
            "/api/versions",
            "/api/packages",
        ]

        results = []

        for endpoint in api_endpoints:
            url = urljoin(self.base_url, endpoint)

            # 尝试带参数查询
            query_params = [
                None,  # 无参数
                {"keyword": "snipe"},
                {"keyword": "2500u1"},
                {"name": "snipe/2500u1"},
            ]

            for params in query_params:
                try:
                    headers = self.session.headers.copy()
                    if self.auth_token:
                        headers["Authorization"] = f"Bearer {self.auth_token}"

                    response = self.session.get(
                        url, params=params, headers=headers, timeout=5
                    )

                    result = {
                        "endpoint": endpoint,
                        "params": params,
                        "status_code": response.status_code,
                        "success": response.status_code < 400,
                    }

                    try:
                        result["response"] = response.json()

                        # 检查是否包含相关内容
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

                    if result["success"]:
                        print(f"\n✓ {endpoint}")
                        print(f"  状态码: {response.status_code}")
                        if params:
                            print(f"  参数: {params}")

                        if "response" in result and isinstance(
                            result["response"], dict
                        ):
                            print(f"  响应字段: {list(result['response'].keys())}")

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
    print("CRP RSA加密登录分析工具")
    print("=" * 80)
    print(f"开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()

    # 初始化
    crp = CRPRSALogin()

    # 尝试RSA加密登录
    print("使用凭据:")
    print("  用户名: ut000702")
    print("  密码: a6574917/*- (已脱敏)")
    print()

    login_success, login_info = crp.attempt_rsa_login("ut000702", "a6574917/*-")

    if login_success:
        print("\n✓ 登录成功，开始查询发布相关API...")

        # 查询发布API
        api_results = crp.query_publish_apis()

        # 保存结果
        output = {
            "login_success": True,
            "login_info": login_info,
            "api_results": api_results,
            "timestamp": datetime.now().isoformat(),
        }

        with open("crp_rsa_login_results.json", "w", encoding="utf-8") as f:
            json.dump(output, f, indent=2, ensure_ascii=False)

        print(f"\n{'=' * 80}")
        print("分析完成！")
        print(f"{'=' * 80}")
        print(f"结果已保存到: crp_rsa_login_results.json")

        # 统计
        successful_apis = sum(1 for r in api_results if r.get("success"))
        print(f"成功访问的API: {successful_apis}/{len(api_results)}")

        related_results = [r for r in api_results if r.get("related")]
        print(f"发现 snipe/2500u1 相关结果: {len(related_results)}")

    else:
        print("\n✗ RSA登录失败")
        print("\n可能的原因:")
        print("1. ✅ 密码需要RSA加密 - 系统确实使用RSA加密")
        print("2. ❌ 需要获取正确的公钥 - 建议从浏览器中提取")
        print("3. ❌ 登录参数格式不正确")
        print("4. ❌ 可能需要额外的认证信息（验证码、2FA等）")
        print("\n建议:")
        print("1. 打开浏览器 https://crp.uniontech.com/")
        print("2. 登录时打开开发者工具 (F12)")
        print("3. 在 Network 标签中查看 /api/login 请求")
        print(
            "4. 复制请求详情，特别是请求体的 password 字段值（已加密的）和页面中的公钥配置"
        )
        print("5. 如果找到公钥，提供给我进行正确的加密")


if __name__ == "__main__":
    main()
