# Candidato de fontes 0.1.0 — laboratório offline

Pacote interno para revisão e testes, sem executáveis, provedores externos,
estado Terraform, planos, credenciais ou variáveis locais. Python 3.10+
(biblioteca padrão) gera o ZIP; instale separadamente Terraform 1.9.8
para validar o laboratório. Não execute apply, nem conecte contas de nuvem.

Da raiz de uma árvore estável e confiável, escolha um destino novo:

```sh
python3 scripts/package_candidate.py /tmp/infra-candidato.zip
python3 -m zipfile -e /tmp/infra-candidato.zip /tmp/infra-extraido
cd /tmp/infra-extraido
sha256sum -c SHA256SUMS
terraform fmt -check -recursive
terraform -chdir=terraform init -backend=false
terraform -chdir=terraform validate -no-color
terraform -chdir=terraform test -no-color
```

Todos os testes Terraform são de plano e o único recurso é terraform_data.
A receita fixa a lista de entradas, horários e permissões internas; com os
mesmos arquivos, duas gerações produzem bytes idênticos. Cada fonte precisa
ser regular sem aliases e tem limite de 2 MiB. O destino é exclusivo,
com permissão máxima 0600 em POSIX. Não é snapshot atômico: não altere
fontes ou diretórios enquanto empacota. Use uma pasta privada e confiável.
O manifesto comprova integridade, não autoria. Para voltar à versão anterior,
extraia o candidato anterior, confira seu manifesto e execute os mesmos
testes, sem reutilizar planos ou estado.

A licença autoral não está definida; este candidato não autoriza
redistribuição comercial. Não inclui binários ou licença do Terraform.
