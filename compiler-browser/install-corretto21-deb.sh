#!/usr/bin/env bash
# Run inside WSL/Linux. No sudo, system package installation or checksum bypass.
set -euo pipefail
version='21.0.12.12.1'
sha='0c93b8ff1cc032ff8d4e1409d03c3e097d03db3ab912c73a877080572c0727c0'
url='https://corretto.aws/downloads/resources/21.0.12.12.1/java-21-amazon-corretto-jdk_21.0.12.12-1_amd64.deb'
root="${PLAYGROUND_JDK_ROOT:-$HOME/.ristretto/linux-x64}"
mkdir -p "$root"
destination="$root/$version"
if [[ -e "$destination" ]]; then
  echo "Destination already exists. Choose a fresh PLAYGROUND_JDK_ROOT; existing cache is untouched." >&2
  exit 1
fi
tmp="$(mktemp -d "$root/.corretto-deb.XXXXXXXX")"
trap 'rm -rf -- "$tmp"' EXIT
if [[ $# -gt 1 ]]; then echo "Usage: $0 [official-package.deb]" >&2; exit 1; fi
if [[ $# -eq 1 ]]; then
  cp -- "$1" "$tmp/jdk.deb"
else
  curl --proto '=https' --tlsv1.2 -fL --connect-timeout 15 --max-time 600 --speed-time 45 --speed-limit 1024 --retry 2 --retry-max-time 900 "$url" -o "$tmp/jdk.deb"
fi
printf '%s  %s\n' "$sha" "$tmp/jdk.deb" | sha256sum -c -
dpkg-deb -x "$tmp/jdk.deb" "$tmp/extracted"
mapfile -t releases < <(find "$tmp/extracted" -type f -name release)
matches=()
for release in "${releases[@]}"; do
  home="$(dirname "$release")"
  if grep -Fxq "IMPLEMENTOR_VERSION=\"Corretto-$version\"" "$release" &&
     [[ -s "$home/jmods/java.base.jmod" && -s "$home/jmods/jdk.compiler.jmod" && -x "$home/bin/jlink" && -x "$home/bin/javac" ]]; then
    matches+=("$home")
  fi
done
if [[ ${#matches[@]} -ne 1 ]]; then
  echo "Official package did not contain exactly one complete expected JDK; no installation performed." >&2
  exit 1
fi
mv -T -- "${matches[0]}" "$destination"
printf 'Installed verified Corretto %s at %s\n' "$version" "$destination"
printf 'Use PLAYGROUND_JDK_ROOT=%s with the Linux runtime builder.\n' "$root"
