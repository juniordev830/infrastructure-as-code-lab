# Guia de validação — Infrastructure as Code Lab

## Estado e abrangência

Laboratório Terraform baseado em `terraform_data`, sem provisionamento externo nem gasto em nuvem.

## Fontes para revisão

`terraform/` e arquivos de teste Terraform; `README.md`.

## Comandos de verificação

`terraform fmt -check -recursive`; `terraform -chdir=terraform init -backend=false`; `terraform -chdir=terraform validate`; `terraform -chdir=terraform test`.

Os testes automatizados devem ser revisados junto do código. Caso não tenham sido executados, registrar essa limitação no PR.

## Matriz de regressão

Validar valores de variáveis inválidos, ambientes fora do enum permitido, plano de mudança e atualização sem efeitos colaterais.

## Cenários de proteção orçamentária

1. Execute `terraform -chdir=terraform init -backend=false`.
2. Com `enforce_budget_limit=false`, verifique que estimativas acima do teto geram `over_budget`, sem impedir o plano.
3. Com `enforce_budget_limit=true`, confirme que `estimated_monthly_cost_usd=100` e `monthly_budget_usd=100` permitem o plano.
4. Com proteção ativa, confirme que estimativa `101` para orçamento `100` falha.
5. Com proteção ativa e orçamento `0`, confirme que o plano falha.
6. Rode `terraform -chdir=terraform test -no-color` e registre o resultado da automação.

O limite protege somente a validação do plano neste laboratório. Os números são estimados e manuais; não substituem políticas de custo, IAM nem monitoramento de faturas.

## Cenários de projeção mensal

- Estimativa de 95 USD, orçamento de 100 USD, crescimento de 10% e três meses: conferir valores 95, 104,50 e 114,95.
- Crescimento de 0%: todos os meses repetem a estimativa inicial.
- Crescimento negativo: os valores devem diminuir de forma composta.
- Sem orçamento definido: `exceeds_budget` deve permanecer `null`.
- Rejeitar `forecast_months` igual a zero ou fracionário e crescimento fora do intervalo permitido.
- No horizonte máximo de 24 meses, crescimento de -100% preserva o mês inicial e zera os outros 23.
- Entradas escalares explícitas `null` são inválidas; o arquivo `terraform/tests/scalar_null.tftest.hcl` exige falha da variável correspondente, sem exceções genéricas. A omissão mantém o padrão.

A projeção é informativa por padrão. O controle `enforce_budget_limit` valida somente o mês inicial; `enforce_forecast_budget_limit` pode opcionalmente bloquear excessos em qualquer mês futuro.

## Cenários do bloqueio por horizonte

- Sem `enforce_forecast_budget_limit`, o plano deve permitir meses acima do orçamento e informá-los em `forecast_risk_summary`.
- Com a proteção ativa, o cenário inicial 95 USD, orçamento 100 USD, crescimento 10% e 3 meses deve falhar (excesso a partir do mês 2).
- Estimativa inicial 60 USD com crescimento de 10% e orçamento 100 USD deve permitir planejamento em 3 meses.
- Orçamento ausente ou zero deve impedir o plano quando o bloqueio futuro estiver ativado.
- Igualdade exata com o limite é permitida.
- Quando o primeiro mês estiver acima do limite e os custos forem decrescentes, o plano ainda deve falhar.
- As opções `enforce_budget_limit` e `enforce_forecast_budget_limit` não devem ativar uma à outra implicitamente.

## Cenários do limite acumulado do período

- Sem `forecast_total_budget_usd`, o status deve ser `not_configured` e saldo e utilização devem ser `null`.
- Com custo mensal de 80 USD durante três meses, custo acumulado de 240 USD e teto de 300 USD, conferir saldo 60 e utilização 80%.
- Valor acumulado igual ao teto deve ser `within_budget`, não excesso.
- Total de 300 USD e teto de 250 USD: `over_budget`, com saldo -50, sem bloquear o plano por padrão.
- Com `enforce_forecast_total_budget=true`, bloquear somente se o total ultrapassar um teto positivo ou se o teto estiver ausente.
- Confirmar independência entre `enforce_forecast_total_budget` e `enforce_forecast_budget_limit`: meses individualmente permitidos ainda podem violar o total.
- Rejeitar valores negativos e valores acima de 240.000.000 USD para o orçamento acumulado.

## Cenários do alerta antecipado

- Sem orçamento: `forecast_warning_summary.status=not_configured` e nenhum mês de aviso.
- Com orçamento de 100 USD e estimativa de 79 USD: status `healthy` para limite de alerta padrão (80%).
- Exatamente 80 USD (80%): o mês deve aparecer em `warning_months`.
- Exatamente 100 USD: ainda é `warning`, **não** `over_budget`.
- Estimativa 95 USD, orçamento 100, crescimento 10% em três meses: aviso no mês 1 e excesso nos meses 2 e 3, com `over_budget` como status geral.
- O limite opcional de 90% deve substituir o padrão de 80%.
- Valores de percentual negativos ou acima de 100 devem ser rejeitados.

## Cenários de rateio por serviços

- Serviços `api=60` e `database=40` com total `100`: status `matched`, parcelas de 60% e 40%.
- Serviços totalizando `100` com estimativa `150`: status `underallocated`; a diferença precisa ser `-50`.
- Total alocado acima da estimativa: status `overallocated`.
- Sem serviços: status `not_configured`, mesmo quando a estimativa total é zero.
- Com `enforce_allocation_match=true`, bloquear plano sem serviços ou com soma diferente do total.
- Rejeitar valores negativos, nomes inválidos e mais de 25 serviços; não dividir por zero em rateio zerado.

## Cenários de risco no horizonte

- Valor inicial 95, crescimento mensal 10%, orçamento 100 e horizonte de 3 meses: acumulado `314.45`, pico `114.95`, excesso em meses 2 e 3.
- Valor igual ao orçamento não é excesso.
- Sem orçamento, risco agregado permanece `not_configured`.
- Com crescimento negativo, sinalizar o primeiro mês se ele já ultrapassar o orçamento.
- Um horizonte de apenas um mês deve continuar válido.

## Próximo incremento fundamentado

Manter plano reproduzível sem cloud. Só adicionar provedores de verdade com conta de testes, política de custos e limpeza documentada.

## Critérios de contribuição

- [ ] Alteração atende comportamento verificável.
- [ ] Foi criada evidência de teste ou procedimento reproduzível.
- [ ] Nenhuma credencial ou dado pessoal foi versionado.
- [ ] O PR identifica claramente o que mudou e o que ainda falta.

## Candidato interno

Execute `python3 -m unittest discover -s tests -v` para verificar reconstrução
idêntica, manifesto, exclusão de arquivos locais e preservação do destino.
O [guia de candidato](CANDIDATO.md) mostra como validar o Terraform na
extração limpa, apenas por plano.
