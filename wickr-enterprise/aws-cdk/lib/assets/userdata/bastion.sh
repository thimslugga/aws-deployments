#!/bin/bash
set -euo pipefail

# Important logs:
# /var/log/cloud-init.log and
# /var/log/cloud-init-output.log

TINYPROXY_VERSION="1.11.2"
SHA512="d7cdc3aa273881ca1bd3027ff83d1fa3d3f40424a3f665ea906a3de059df2795455b65aeebde0f75ae5cacf9bba57219bc0c468808a9a75278e93f8d7913bac5"

# Install KOTS CLI
curl -sSfL https://kots.io/install | bash

# Install tinyproxy to proxy connections to the EKS API

# Install build dependencies
yum install -y \
  curl \
  wget \
  gcc \
  make

# Download and build tinyproxy from source
curl -sSfL https://github.com/tinyproxy/tinyproxy/releases/download/${TINYPROXY_VERSION}/tinyproxy-${TINYPROXY_VERSION}.tar.gz \
  -o tinyproxy-${TINYPROXY_VERSION}.tar.gz
echo "${SHA512}  tinyproxy-${TINYPROXY_VERSION}.tar.gz" | sha512sum --check || exit 1

tar xzf tinyproxy-${TINYPROXY_VERSION}.tar.gz
cd ./tinyproxy-${TINYPROXY_VERSION}
./configure --prefix= \
  && make \
  && make install

# Remove build dependencies
yum remove -y gcc make

# Create tinyproxy configuration
sed -i 's/#PidFile /PidFile /' /etc/tinyproxy/tinyproxy.conf
echo "Listen 127.0.0.1" >> /etc/tinyproxy/tinyproxy.conf

# The directory will be created at boot and its content should be preserved.
cat << "EOF" | tee /etc/tmpfiles.d/tinyproxy.conf
d /var/run/tinyproxy
x /var/run/tinyproxy/*

EOF

systemd-tmpfiles --create

cat << "EOF" | tee /etc/systemd/system/tinyproxy.service
# /etc/systemd/system/tinyproxy.service
[Unit]
Description=A small, efficient HTTP/SSL proxy daemon
Documentation=man:tinyproxy(8)
After=network.target

[Service]
Type=forking
PIDFile=/var/run/tinyproxy/tinyproxy.pid
ExecStart=/usr/bin/tinyproxy
ExecReload=/bin/kill -HUP $MAINPID

[Install]
WantedBy=multi-user.target

EOF

systemctl daemon-reload
systemctl enable --now tinyproxy
