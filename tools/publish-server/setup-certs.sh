#!/bin/bash
# SSL 证书生成脚本
# 用法: bash setup-certs.sh

CERTS_DIR="$(dirname "$0")/certs"
mkdir -p "$CERTS_DIR"

echo "=== SSL 证书设置 ==="
echo ""
echo "选择方式:"
echo "  1. 有域名 → Let's Encrypt 免费证书（推荐）"
echo "  2. 只有 IP → 自签名证书（客户端需跳过验证）"
echo ""
read -p "输入 1 或 2: " choice

if [ "$choice" = "1" ]; then
    read -p "域名（如 publish.example.com）: " DOMAIN
    echo ""
    echo "运行 certbot 获取证书..."
    docker run --rm \
        -v "$CERTS_DIR:/etc/letsencrypt" \
        -v "$(dirname "$0")/certbot_data:/var/www/certbot" \
        certbot/certbot certonly --webroot \
        -w /var/www/certbot \
        -d "$DOMAIN" \
        --agree-tos --non-interactive \
        --email admin@"$DOMAIN"

    # 链接到 nginx 期望的位置
    LIVE_DIR="$CERTS_DIR/live/$DOMAIN"
    if [ -d "$LIVE_DIR" ]; then
        cp "$LIVE_DIR/fullchain.pem" "$CERTS_DIR/fullchain.pem"
        cp "$LIVE_DIR/privkey.pem" "$CERTS_DIR/privkey.pem"
        echo "✅ 证书已保存到 $CERTS_DIR/"
    else
        echo "❌ certbot 失败，检查域名 DNS 是否正确解析到本机"
    fi

elif [ "$choice" = "2" ]; then
    echo ""
    echo "生成自签名证书（有效期 365 天）..."
    openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
        -keyout "$CERTS_DIR/privkey.pem" \
        -out "$CERTS_DIR/fullchain.pem" \
        -subj "/CN=PublishServer"
    echo "✅ 自签名证书已生成"

    echo ""
    echo "⚠️  自签名证书不受浏览器信任，客户端需要跳过验证："
    echo "    export PUBLISH_INSECURE=1"
else
    echo "无效选择"
fi
