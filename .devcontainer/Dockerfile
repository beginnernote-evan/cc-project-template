# PC上で開発・テストするための環境。対象マイコン用のコンパイラは含まない。
# 決まったら .github/harness-config.yaml に記録し、ここに追加する。
FROM mcr.microsoft.com/devcontainers/cpp:3.0.11-trixie

ARG TZ=Asia/Tokyo
ENV TZ="$TZ"

RUN apt-get update && apt-get install -y --no-install-recommends \
    clang-format \
    clang-tidy \
    libgtest-dev \
    libgmock-dev \
    python3 \
    python3-venv \
    aggregate \
    bind9-dnsutils \
    iproute2 \
    ipset \
    iptables \
    jq \
  && apt-get clean && rm -rf /var/lib/apt/lists/*

# Python の開発ツール
COPY requirements-dev.txt /tmp/requirements-dev.txt
RUN python3 -m venv /opt/venv \
  && /opt/venv/bin/pip install --no-cache-dir -r /tmp/requirements-dev.txt \
  && chown -R vscode:vscode /opt/venv \
  && rm /tmp/requirements-dev.txt
ENV PATH="/opt/venv/bin:$PATH"

# ホスト側の生成物と混ざらないよう、ボリュームの接続先を用意する
RUN mkdir -p /workspace/.venv /workspace/build && chown -R vscode:vscode /workspace

# 一般ユーザーが sudo で実行できるのは、通信制限の設定だけにする
COPY init-firewall.sh /usr/local/bin/init-firewall.sh
RUN chown root:root /usr/local/bin/init-firewall.sh \
  && chmod 0755 /usr/local/bin/init-firewall.sh \
  && rm -f /etc/sudoers.d/vscode \
  && echo "vscode ALL=(root) NOPASSWD: /usr/local/bin/init-firewall.sh" > /etc/sudoers.d/vscode-firewall \
  && chmod 0440 /etc/sudoers.d/vscode-firewall \
  && visudo -c

WORKDIR /workspace
USER vscode
