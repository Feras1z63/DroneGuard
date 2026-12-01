#!/usr/bin/env bash
set -eu
umask 077

SOURCE=$(realpath "${1:?Provide original BIN path}")
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT

cd "$WORK"
mkdir -p keys evidence

cp "$SOURCE" evidence/TC2_original.BIN

openssl genpkey -algorithm ED25519 -out keys/private.pem
openssl pkey -in keys/private.pem -pubout -out keys/public.pem

sha256sum evidence/TC2_original.BIN > manifest.sha256

openssl pkeyutl -sign -rawin \
  -inkey keys/private.pem \
  -in manifest.sha256 -out manifest.sig

mkdir -p tests

for t in T01 T02 T03 T04 T05; do
    mkdir -p "tests/$t/evidence"
    cp evidence/TC2_original.BIN "tests/$t/evidence/"
    cp manifest.sha256 manifest.sig "tests/$t/"
done

printf 'SF01_TEST_MODIFICATION' >> tests/T02/evidence/TC2_original.BIN
printf '\n' >> tests/T03/manifest.sha256
printf 'SF01_TEST_MODIFICATION' >> tests/T04/evidence/TC2_original.BIN

(cd tests/T04 && sha256sum evidence/TC2_original.BIN > manifest.sha256)

openssl genpkey -algorithm ED25519 -out keys/untrusted.pem
openssl pkey -in keys/untrusted.pem -pubout -out keys/untrusted_public.pem

passed=0

for t in T01 T02 T03 T04 T05; do
    key="$WORK/keys/public.pem"
    expected_hash=0
    expected_sig=0

    case "$t" in
        T02) expected_hash=1 ;;
        T03|T04) expected_sig=1 ;;
        T05)
            expected_sig=1
            key="$WORK/keys/untrusted_public.pem"
            ;;
    esac

    cd "$WORK/tests/$t"

    hash_rc=0
    sig_rc=0

    sha256sum -c manifest.sha256 >/dev/null 2>&1 || hash_rc=$?

    openssl pkeyutl -verify -pubin \
      -inkey "$key" -rawin \
      -in manifest.sha256 \
      -sigfile manifest.sig >/dev/null 2>&1 || sig_rc=$?

    if [ "$hash_rc" -eq "$expected_hash" ] &&
       [ "$sig_rc" -eq "$expected_sig" ]; then
        echo "$t: Hash=$hash_rc Signature=$sig_rc PASS"
        passed=$((passed+1))
    else
        echo "$t: Hash=$hash_rc Signature=$sig_rc FAIL"
    fi
done

echo "Total passed: $passed/5"
test "$passed" -eq 5
