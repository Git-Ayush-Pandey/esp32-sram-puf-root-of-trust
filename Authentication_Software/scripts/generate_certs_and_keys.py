"""Generate local TLS 1.3 CA + IDP/Demo HTTPS certificates and demo enrollment artifacts."""

from __future__ import annotations

import datetime
import ipaddress
import os
import sys
from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parents[1]
_SHARED_PY = str(_PROJECT_ROOT / "shared-protocol" / "python")
if _SHARED_PY not in sys.path:
    sys.path.insert(0, _SHARED_PY)

from btp3_proto._bootstrap import ensure_project_venv

if __name__ == "__main__":
    ensure_project_venv(_PROJECT_ROOT)

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID


def generate_local_pki(certs_dir: str | Path) -> dict[str, Path]:
    certs = Path(certs_dir)
    certs.mkdir(parents=True, exist_ok=True)
    ca_cert_path = certs / "ca.crt"
    ca_key_path = certs / "ca.key"

    now = datetime.datetime.now(datetime.timezone.utc)
    if ca_cert_path.exists() and ca_key_path.exists():
        ca_key = serialization.load_pem_private_key(ca_key_path.read_bytes(), password=None)
        ca_cert = x509.load_pem_x509_certificate(ca_cert_path.read_bytes())
    else:
        ca_key = ec.generate_private_key(ec.SECP256R1())
        ca_name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "BTP3 Local Dev CA")])
        ca_cert = (
            x509.CertificateBuilder()
            .subject_name(ca_name)
            .issuer_name(ca_name)
            .public_key(ca_key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(now - datetime.timedelta(minutes=5))
            .not_valid_after(now + datetime.timedelta(days=365))
            .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
            .add_extension(x509.SubjectKeyIdentifier.from_public_key(ca_key.public_key()), critical=False)
            .add_extension(
                x509.KeyUsage(
                    digital_signature=True,
                    key_cert_sign=True,
                    crl_sign=True,
                    content_commitment=False,
                    key_encipherment=False,
                    data_encipherment=False,
                    key_agreement=False,
                    encipher_only=False,
                    decipher_only=False,
                ),
                critical=True,
            )
            .sign(ca_key, hashes.SHA256())
        )
        ca_key_path.write_bytes(
            ca_key.private_bytes(
                serialization.Encoding.PEM,
                serialization.PrivateFormat.PKCS8,
                serialization.NoEncryption(),
            )
        )
        os.chmod(ca_key_path, 0o600)
        ca_cert_path.write_bytes(ca_cert.public_bytes(serialization.Encoding.PEM))

    def _issue_leaf(name_prefix: str, cn: str) -> tuple[Path, Path]:
        crt_p = certs / f"{name_prefix}.crt"
        key_p = certs / f"{name_prefix}.key"
        if crt_p.exists() and key_p.exists():
            return crt_p, key_p
        leaf_key = ec.generate_private_key(ec.SECP256R1())
        subj = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, cn)])
        san = x509.SubjectAlternativeName(
            [
                x509.DNSName("localhost"),
                x509.IPAddress(ipaddress.ip_address("127.0.0.1")),
            ]
        )
        leaf_cert = (
            x509.CertificateBuilder()
            .subject_name(subj)
            .issuer_name(ca_cert.subject)
            .public_key(leaf_key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(now - datetime.timedelta(minutes=5))
            .not_valid_after(now + datetime.timedelta(days=365))
            .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
            .add_extension(x509.SubjectKeyIdentifier.from_public_key(leaf_key.public_key()), critical=False)
            .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()), critical=False)
            .add_extension(
                x509.KeyUsage(
                    digital_signature=True,
                    key_encipherment=True,
                    content_commitment=False,
                    data_encipherment=False,
                    key_agreement=False,
                    key_cert_sign=False,
                    crl_sign=False,
                    encipher_only=False,
                    decipher_only=False,
                ),
                critical=True,
            )
            .add_extension(
                x509.ExtendedKeyUsage([x509.oid.ExtendedKeyUsageOID.SERVER_AUTH]),
                critical=False,
            )
            .add_extension(san, critical=False)
            .sign(ca_key, hashes.SHA256())
        )
        key_p.write_bytes(
            leaf_key.private_bytes(
                serialization.Encoding.PEM,
                serialization.PrivateFormat.PKCS8,
                serialization.NoEncryption(),
            )
        )
        os.chmod(key_p, 0o600)
        crt_p.write_bytes(leaf_cert.public_bytes(serialization.Encoding.PEM))
        return crt_p, key_p

    idp_crt, idp_key = _issue_leaf("idp", "127.0.0.1")
    demo_crt, demo_key = _issue_leaf("demo", "127.0.0.1")
    return {
        "ca_cert": ca_cert_path,
        "idp_cert": idp_crt,
        "idp_key": idp_key,
        "demo_cert": demo_crt,
        "demo_key": demo_key,
    }


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    out = generate_local_pki(root / "data" / "certs")
    print("Generated local TLS 1.3 PKI:", {k: str(v) for k, v in out.items()})
