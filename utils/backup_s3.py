"""Cópia do backup do banco para um Bucket S3 (Railway Bucket ou qualquer serviço compatível com S3), FORA do volume do bot.

Fica inerte sem configuração: só age se houver bucket, chave e segredo no ambiente. Variáveis (as do Railway Bucket valem direto):
  AWS_S3_BUCKET_NAME / BACKUP_S3_BUCKET     nome do bucket
  AWS_ACCESS_KEY_ID / AWS_SECRET_ACCESS_KEY credenciais
  AWS_ENDPOINT_URL / BACKUP_S3_ENDPOINT     endereço do serviço (o Railway informa)
  AWS_DEFAULT_REGION / BACKUP_S3_REGION     região (padrão "auto")
  BACKUP_S3_PREFIXO (padrão "kiza/"), BACKUP_S3_RETENCAO (padrão 30 cópias)
O arquivo sobe compactado (.db.gz). Falha aqui nunca derruba o backup local: só vai para o log."""
from __future__ import annotations

import gzip
import logging
import os
import shutil
import tempfile
from pathlib import Path
from typing import Any, Optional

log = logging.getLogger("kiza.backup_s3")


def _env(*nomes: str, padrao: str = "") -> str:
    for n in nomes:
        v = os.getenv(n, "").strip()
        if v:
            return v
    return padrao


def configuracao() -> Optional[dict[str, Any]]:
    """Dicionário de configuração, ou None se faltar bucket/credenciais (função desligada)."""
    bucket = _env("BACKUP_S3_BUCKET", "AWS_S3_BUCKET_NAME")
    chave = _env("AWS_ACCESS_KEY_ID", "BACKUP_S3_ACCESS_KEY")
    segredo = _env("AWS_SECRET_ACCESS_KEY", "BACKUP_S3_SECRET_KEY")
    if not (bucket and chave and segredo):
        return None
    try:
        retencao = max(1, int(_env("BACKUP_S3_RETENCAO", padrao="30")))
    except ValueError:
        retencao = 30
    return {
        "bucket": bucket,
        "chave": chave,
        "segredo": segredo,
        "endpoint": _env("BACKUP_S3_ENDPOINT", "AWS_ENDPOINT_URL", "AWS_ENDPOINT_URL_S3") or None,
        "regiao": _env("BACKUP_S3_REGION", "AWS_DEFAULT_REGION", padrao="auto"),
        "prefixo": _env("BACKUP_S3_PREFIXO", padrao="kiza/"),
        "retencao": retencao,
    }


def _cliente(cfg: dict[str, Any]) -> Any:
    import boto3  # import tardio: sem a função ligada o bot nem precisa da biblioteca
    from botocore.config import Config

    return boto3.client(
        "s3",
        endpoint_url=cfg["endpoint"],
        region_name=cfg["regiao"],
        aws_access_key_id=cfg["chave"],
        aws_secret_access_key=cfg["segredo"],
        config=Config(retries={"max_attempts": 3, "mode": "standard"}, signature_version="s3v4"),
    )


def enviar(caminho: Path, cliente: Any = None, cfg: Optional[dict[str, Any]] = None) -> Optional[str]:
    """Compacta e envia o arquivo; depois apaga as cópias mais antigas além da retenção. Devolve a chave enviada (ou None se desligado).
    Síncrono (rede e disco): chame com asyncio.to_thread."""
    cfg = cfg or configuracao()
    if cfg is None:
        return None
    cliente = cliente or _cliente(cfg)
    chave = f"{cfg['prefixo']}{caminho.name}.gz"
    with tempfile.TemporaryDirectory() as tmp:
        gz = Path(tmp) / (caminho.name + ".gz")
        with open(caminho, "rb") as origem, gzip.open(gz, "wb", compresslevel=6) as destino:
            shutil.copyfileobj(origem, destino)
        cliente.upload_file(str(gz), cfg["bucket"], chave)
    _aparar(cliente, cfg)
    return chave


def _aparar(cliente: Any, cfg: dict[str, Any]) -> int:
    """Mantém só as `retencao` cópias mais recentes do prefixo. Devolve quantas apagou."""
    itens: list[dict[str, Any]] = []
    token = None
    while True:
        args = {"Bucket": cfg["bucket"], "Prefix": cfg["prefixo"]}
        if token:
            args["ContinuationToken"] = token
        r = cliente.list_objects_v2(**args)
        itens += [o for o in r.get("Contents", []) if o["Key"].endswith(".gz")]
        if not r.get("IsTruncated"):
            break
        token = r.get("NextContinuationToken")
    itens.sort(key=lambda o: o["Key"])  # o nome tem a data: ordem alfabética = ordem de criação
    sobra = itens[: -cfg["retencao"]] if len(itens) > cfg["retencao"] else []
    for o in sobra:
        cliente.delete_object(Bucket=cfg["bucket"], Key=o["Key"])
    return len(sobra)
