"""Cópia do backup para o Bucket S3: inerte sem configuração, compacta, sobe e apara as antigas (cliente falso, sem rede)."""
import gzip
from pathlib import Path

from utils import backup_s3

CFG = {"bucket": "b", "chave": "k", "segredo": "s", "endpoint": None, "regiao": "auto", "prefixo": "kiza/", "retencao": 2}


class FakeS3:
    def __init__(self):
        self.objetos = {}
        self.apagados = []

    def upload_file(self, caminho, bucket, chave):
        self.objetos[chave] = Path(caminho).read_bytes()

    def list_objects_v2(self, **args):
        return {"Contents": [{"Key": k} for k in self.objetos if k.startswith(args["Prefix"])], "IsTruncated": False}

    def delete_object(self, Bucket, Key):
        self.objetos.pop(Key)
        self.apagados.append(Key)


def test_sem_variaveis_fica_desligado(monkeypatch):
    for n in ("BACKUP_S3_BUCKET", "AWS_S3_BUCKET_NAME", "AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "BACKUP_S3_ACCESS_KEY", "BACKUP_S3_SECRET_KEY"):
        monkeypatch.delenv(n, raising=False)
    assert backup_s3.configuracao() is None
    assert backup_s3.enviar(Path("nao-existe.db")) is None


def test_configuracao_le_as_variaveis_do_railway(monkeypatch):
    monkeypatch.setenv("AWS_S3_BUCKET_NAME", "meu-bucket")
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "id")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "seg")
    monkeypatch.setenv("AWS_ENDPOINT_URL", "https://exemplo.invalid")
    cfg = backup_s3.configuracao()
    assert cfg["bucket"] == "meu-bucket" and cfg["endpoint"] == "https://exemplo.invalid" and cfg["retencao"] == 30


def test_envia_compactado_e_apara(tmp_path):
    s3 = FakeS3()
    for dia in ("20260101", "20260102", "20260103"):
        arq = tmp_path / f"kiza-{dia}-000000.db"
        arq.write_bytes(b"banco " + dia.encode())
        chave = backup_s3.enviar(arq, s3, CFG)
    assert chave == "kiza/kiza-20260103-000000.db.gz"
    assert gzip.decompress(s3.objetos[chave]) == b"banco 20260103"
    assert sorted(s3.objetos) == ["kiza/kiza-20260102-000000.db.gz", "kiza/kiza-20260103-000000.db.gz"]
    assert s3.apagados == ["kiza/kiza-20260101-000000.db.gz"]
