#!/bin/sh
set -eu

export PATH="$HOME/.local/bin:$PATH"

set --
for entry in python3:python3 git:git gh:gh rg:ripgrep curl:curl; do
    if ! command -v "${entry%%:*}" >/dev/null 2>&1; then
        set -- "$@" "${entry#*:}"
    fi
done

if [ "$#" -gt 0 ]; then
    helper=/usr/local/bin/cloud-agent-packages
    if [ ! -x "$helper" ]; then
        printf '%s\n' "Cloud package helper unavailable. Missing packages: $*" >&2
        exit 1
    fi
    if [ "$(id -u)" -eq 0 ]; then
        "$helper" update
        "$helper" install "$@"
    else
        sudo -n "$helper" update
        sudo -n "$helper" install "$@"
    fi
fi

if ! command -v rtk >/dev/null 2>&1; then
    case "$(uname -m)" in
        x86_64)
            asset=rtk-x86_64-unknown-linux-musl.tar.gz
            digest=9bafb356450fb0f66a7f2d68d0468d1b1e270163f1620574e67a4c8f816d9610
            ;;
        aarch64)
            asset=rtk-aarch64-unknown-linux-gnu.tar.gz
            digest=2e171f1d1c76086bb447e372d9332869d2cd3cc106c08c6e5fbd102b12e91ad9
            ;;
        *) printf '%s\n' 'RTK bootstrap requires Linux x86-64 or ARM64.' >&2; exit 1 ;;
    esac
    checkout=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
    mkdir -p "$HOME/.local/bin" "$checkout/results"
    scratch=$(mktemp -d "$checkout/results/.michelinix-rtk.XXXXXX")
    trap 'rm -rf -- "$scratch"' EXIT
    curl -fsSL --max-time 60 -o "$scratch/$asset" "https://github.com/rtk-ai/rtk/releases/download/v0.38.0/$asset"
    printf '%s  %s\n' "$digest" "$scratch/$asset" | sha256sum -c -
    tar -xzf "$scratch/$asset" -C "$scratch" rtk
    install -m 0755 "$scratch/rtk" "$HOME/.local/bin/rtk"
fi

rtk proxy python3 -B -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else "Python 3.11 or newer is required")'
rtk --version
