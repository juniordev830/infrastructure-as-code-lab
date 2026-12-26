# Infrastructure as Code Lab

**Navegação** · [Estado](#estado) · [Como executar](#como-executar) · [Testes](#testes) · [Código e estudo](docs/ENGENHARIA_REVERSA.md)

Laboratório Terraform **sem provedor de nuvem e sem cobrança**: valida variáveis e mantém metadados de um ambiente usando `terraform_data`.

## Estado

**MVP funcional / projeto inicial de portfólio.** Implementa o núcleo descrito abaixo, mas não é produto pronto para produção.

## Arquitetura do laboratório

<!-- mapa-arquitetura: referencia-2026-12-17 -->
```mermaid
flowchart TD
    subgraph MAPA["Laboratório local do Terraform"]
        subgraph entrada["Entrada"]
            vars("Entradas e validações de tipo<br/>variables.tf · módulos de cálculo · *.tfvars")
        end
        subgraph calculo["Estimativas manuais"]
            budget("Estimativa e teto<br/>budget.tf")
            forecast("Projeção mensal<br/>forecast.tf")
            allocation("Rateio por serviço<br/>allocation.tf")
            risk("Risco, alertas e total<br/>risk.tf · alerts.tf · horizon_budget.tf")
            budget -->|"base de cálculo"| forecast
            budget -->|"concilia valores"| allocation
            forecast -->|"resume o horizonte"| risk
        end
        subgraph plano["Plano offline"]
            guard("Precondições e metadados<br/>main.tf · terraform_data")
            output("Resumo do plano<br/>outputs e terraform show")
            guard -->|"estado proposto"| output
        end
        vars -->|"metadados"| guard
        vars -->|"parâmetros manuais"| budget
        budget -->|"verifica teto"| guard
        allocation -->|"verifica conciliação"| guard
        risk -->|"verifica horizonte"| guard
        risk -->|"indicadores"| output
        allocation -->|"rateio"| output
    end
    classDef blue fill:#f0f4ff,stroke:#5975a2,color:#17243b
    classDef green fill:#effbf4,stroke:#537b66,color:#17243b
    classDef peach fill:#fff6eb,stroke:#95664c,color:#17243b
    class vars blue
    class budget,forecast,allocation,risk green
    class guard,output peach
    style entrada fill:#dce7fa,stroke:#5975a2,color:#17243b,rx:12px,ry:12px
    style calculo fill:#dceee5,stroke:#537b66,color:#17243b,rx:12px,ry:12px
    style plano fill:#f5e6d9,stroke:#95664c,color:#17243b,rx:12px,ry:12px
    style MAPA fill:#e4e8fb,stroke:#9b8cba,color:#232642,rx:14,ry:14
    linkStyle default stroke:#51466e,stroke-width:2px
```

As [variáveis](terraform/variables.tf) informam os metadados do ambiente.
As estimativas e os limites são definidos nos módulos de [orçamento](terraform/budget.tf),
[projeção](terraform/forecast.tf), [rateio](terraform/allocation.tf),
[risco](terraform/risk.tf), [alertas](terraform/alerts.tf) e
[teto acumulado](terraform/horizon_budget.tf). O recurso
[`terraform_data`](terraform/main.tf) aplica as precondições antes de gerar o plano.
As verificações em [CI](.github/workflows/ci.yml) executam os
[cenários de teste](terraform/tests/) de plano, sem provisionar recursos de nuvem.

## Como executar

Instale o Terraform 1.9.8 (versão testada no CI). Execute os comandos
na raiz do repositório. Não são necessárias credenciais ou contas de nuvem.

```bash
terraform -chdir=terraform init -backend=false
terraform -chdir=terraform validate
terraform -chdir=terraform plan
```

A saída `environment_summary` exibe ambiente, equipe e serviço em um plano novo, sem precisar aplicar o plano.

## Inspecionar um plano em formato estruturado

Para revisar o que seria alterado sem executar `apply`, grave um plano
local com valores fictícios e inspecione a saída JSON:

```bash
terraform -chdir=terraform plan -input=false -out=demo.tfplan -var="estimated_monthly_cost_usd=80" -var="monthly_budget_usd=100"
terraform -chdir=terraform show -json demo.tfplan > demo-plan.json
```

Em `planned_values.outputs.budget_summary.value`, o exemplo informa
`within_budget`, 20 USD restantes e utilização de 80%. A lista
`resource_changes` contém somente o recurso local `terraform_data`.
Não execute `apply` para esta demonstração. Planos e JSON podem conter
dados sensíveis de projetos reais; mantenha esses arquivos locais e não
os versione.

## Testes

```bash
terraform fmt -check -recursive
terraform -chdir=terraform init -backend=false
terraform -chdir=terraform validate
terraform -chdir=terraform test
```

Com o Terraform 1.9.8, todos os cenários usam `command = plan` e não provisionam recursos. Os testes confirmam metadados, limites, cálculo, alertas, conciliação e rejeição de entradas inválidas. O GitHub Actions executa as mesmas verificações em pushes e pull requests.

Nas entradas escalares (`environment`, `owner`, `service_name`, estimativas, tetos, horizonte, crescimento e limiar de aviso), omitir o valor usa o padrão documentado. Informar `null` explicitamente é inválido e gera o diagnóstico de validação da variável correspondente, sem erros genéricos de função ou comparação. Os controles booleanos de orçamento também rejeitam `null`. As duas opções de rateio (`service_costs_usd` e `enforce_allocation_match`) preservam seus padrões quando recebem `null`, conforme a compatibilidade anterior; os custos individuais não aceitam `null`. Os casos estão em [scalar_null.tftest.hcl](terraform/tests/scalar_null.tftest.hcl), [budget_null.tftest.hcl](terraform/tests/budget_null.tftest.hcl) e [allocation.tftest.hcl](terraform/tests/allocation.tftest.hcl).

## Simulacao de orcamento (sem cloud)

O laboratório agora oferece uma comparação **informativa** entre estimativa mensal e teto definido manualmente, sem acesso a faturas reais e sem provisionar recursos. `monthly_budget_usd = 0` desativa a comparação.

```bash
terraform -chdir=terraform plan -var="estimated_monthly_cost_usd=80" -var="monthly_budget_usd=100"
```

O `budget_summary` mostra o status `within_budget`, `over_budget` ou `not_configured`, a diferença entre orçamento e custo previsto e `utilization_percent` (percentual utilizado). Quando o orçamento é zero, `remaining_usd` e `utilization_percent` são `null` para evitar divisão por zero. Valores acima do teto **não bloqueiam** o plano: a saída é apenas um aviso analítico. Os testes em `terraform/tests/budget.tftest.hcl` cobrem limites e validações.

### Bloqueio opcional no plano

Por padrão, o resultado continua **informativo**: o plano é permitido mesmo quando a estimativa supera o orçamento. Para ativar uma proteção **local e explícita**, use `enforce_budget_limit=true`:

```bash
terraform -chdir=terraform plan -var="estimated_monthly_cost_usd=80" -var="monthly_budget_usd=100" -var="enforce_budget_limit=true"
```

Quando a proteção está ativada, `terraform plan` falha se o teto estiver ausente ou for zero, ou se a estimativa ultrapassar o teto. A igualdade com o limite é aceita. A propriedade `budget_summary.enforcement_enabled` informa o modo configurado.

Para conferir a rejeição, altere a estimativa de `80` para `120` no comando acima. Não é necessário executar `apply`. Os testes automatizados cobrem o modo informativo, a igualdade, valores abaixo/acima do teto e orçamento não configurado.

> **Importante:** o controle compara números fornecidos manualmente; não consulta gastos reais, não impede cobranças externas e não provisiona infraestrutura.

### Projeção mensal de custos (sem cloud)

Para simular uma trajetória de gastos, defina a taxa percentual de crescimento mensal e a quantidade de meses (1 a 24):

```bash
terraform -chdir=terraform plan -var="estimated_monthly_cost_usd=95" -var="monthly_budget_usd=100" -var="monthly_growth_rate_percent=10" -var="forecast_months=3"
```

A saída `forecast_summary.monthly_projection` calcula a partir do primeiro mês **95,00 → 104,50 → 114,95 USD**. Cada mês possui o campo `exceeds_budget`; ele fica `null` quando não há orçamento definido. A taxa aceita entre -100% e 100% e os valores são arredondados a centavos. Com -100%, o primeiro mês mantém a estimativa original e os meses seguintes são zerados.

O bloqueio `enforce_budget_limit`, quando ativado, verifica **somente o custo estimado inicial**. O bloqueio futuro é configurado separadamente com `enforce_forecast_budget_limit`, descrito abaixo. A projeção usa estimativas manuais, não uma previsão de faturas reais.

### Bloqueio opcional de excesso em meses futuros

Para **impedir o plano se qualquer mês projetado ultrapassar o teto**, ative a proteção do horizonte:

```bash
terraform -chdir=terraform plan -var="estimated_monthly_cost_usd=95" -var="monthly_budget_usd=100" -var="monthly_growth_rate_percent=10" -var="forecast_months=3" -var="enforce_forecast_budget_limit=true"
```

Esse exemplo falha, pois os meses 2 e 3 excedem 100 USD. Com `enforce_forecast_budget_limit=false` (padrão), o resultado continua informativo. Quando a proteção está ativa, é obrigatório definir `monthly_budget_usd` maior que zero, e **todos os meses** precisam ficar no limite ou abaixo dele. O campo `forecast_risk_summary.enforcement_enabled` informa se a proteção está ligada.

As proteções são independentes: `enforce_budget_limit` verifica só o mês inicial e `enforce_forecast_budget_limit` verifica o horizonte inteiro. Nenhuma delas controla despesas reais em provedores de nuvem.

### Orçamento acumulado para todo o período

Além dos limites de cada mês, use `forecast_total_budget_usd` para definir um **teto total** para os meses projetados. A saída `forecast_total_budget_summary` compara esse teto ao custo somado e apresenta o saldo e o percentual utilizado.

```bash
terraform -chdir=terraform plan -var="estimated_monthly_cost_usd=95" -var="monthly_growth_rate_percent=10" -var="forecast_months=3" -var="forecast_total_budget_usd=300"
```

No exemplo, a projeção acumula **314,45 USD** em três meses, acima do limite de 300 USD. Por padrão, isso gera apenas um aviso no resultado. Para impedir o plano:

```bash
terraform -chdir=terraform plan -var="estimated_monthly_cost_usd=95" -var="monthly_growth_rate_percent=10" -var="forecast_months=3" -var="forecast_total_budget_usd=300" -var="enforce_forecast_total_budget=true"
```

O valor `0` desativa a comparação total, mas **não é permitido** quando `enforce_forecast_total_budget=true`. Um custo exatamente igual ao teto é aceito. Esse controle é independente das opções que validam cada mês e utiliza somente estimativas manuais, não gastos reais.

### Alertas antecipados de orçamento

A variável `budget_warning_threshold_percent` define em qual percentual do teto mensal o sistema começa a alertar (padrão: **80%**, intervalo: 0 a 100). O controle é **informativo** e não impede o plano:

```bash
terraform -chdir=terraform plan -var="estimated_monthly_cost_usd=95" -var="monthly_budget_usd=100" -var="monthly_growth_rate_percent=10" -var="forecast_months=3" -var="budget_warning_threshold_percent=80"
```

O resultado `forecast_warning_summary` informa os meses próximos do limite e a condição geral `healthy`, `warning`, `over_budget` ou `not_configured`. No exemplo, o mês **1** recebe aviso de aproximação e os meses **2 e 3** ultrapassam o teto. O status geral é `over_budget`, sem confundir aviso com excesso.

Quando não há orçamento, não são gerados alertas. Uma estimativa exatamente igual ao teto é um aviso, não um excesso. Os avisos são calculados exclusivamente sobre estimativas fornecidas manualmente.

### Rateio por serviço e conciliação offline

Use `service_costs_usd` para distribuir uma estimativa mensal por até 25 serviços e verificar se a soma bate com `estimated_monthly_cost_usd`. As chaves dos serviços devem conter letras minúsculas, números ou hifens. O mapa ou a opção de conciliação definidos como `null` usam o padrão (mapa vazio ou `false`), mas o custo de cada serviço deve ser numérico; use `0` para um serviço sem custo.

Em um arquivo `terraform/terraform.tfvars` local (ignorado pelo Git):

```hcl
estimated_monthly_cost_usd = 100
monthly_budget_usd         = 120

service_costs_usd = {
  api      = 60
  database = 40
}

# Opcional: impede o plano se a soma não corresponder ao total.
enforce_allocation_match = true
```

O `allocation_summary` apresenta o total alocado, diferença para a estimativa, percentual por serviço e status `matched`, `underallocated`, `overallocated` ou `not_configured`. Quando `enforce_allocation_match=false` (padrão), a conciliação é informativa. Se ativada, exige ao menos um serviço e que o total alocado e a estimativa sejam iguais após arredondar cada total a centavos (meio centavo arredonda para cima). `difference_usd` continua mostrando a diferença sem arredondamento.

Esses valores são inseridos manualmente, não representam dados reais de faturamento e não criam recursos de nuvem.

### Resumo de riscos da projeção

O `forecast_risk_summary` resume os meses simulados: custo acumulado, maior estimativa mensal, meses que ultrapassariam o teto e primeiro mês com excesso.

Por exemplo, com valor inicial de 95 USD, crescimento de 10%, orçamento de 100 USD e três meses, a simulação retorna **314,45 USD acumulados**, maior mês de **114,95 USD** e excesso começando no mês **2**. Quando o orçamento é zero, o status fica `not_configured` e nenhum mês é marcado como excesso.

Esses cálculos são orientativos; não recuperam faturas nem substituem um monitoramento real de custos.

## Segurança e limitações

MVP não provisiona máquinas, redes nem recursos cloud. Não versionar arquivos `.tfstate` e credenciais. Use `terraform plan` antes de qualquer `apply` em projetos reais.

## Evolução planejada

Adicionar exemplos isolados Docker e módulos de infraestrutura cloud com simulação de custos e limites explícitos.

---
Projeto de Engenharia de Software mantido na conta [juniordev830](https://github.com/juniordev830).

## Guia para contribuir

Veja o [roteiro de testes e manutenção](docs/GUIA_DE_VALIDACAO.md) para validar mudanças com comandos e cenários específicos deste projeto.

## Código e roteiro de estudo

O que a leitura de terraform plan permite verificar antes de mudar o estado local? O [guia de engenharia reversa](docs/ENGENHARIA_REVERSA.md) reúne o mapa dos módulos e uma pergunta técnica baseada no projeto.

## Candidato interno reproduzível

O [guia do candidato 0.1.0](docs/CANDIDATO.md) descreve a geração de um ZIP
de fontes verificáveis e a extração limpa para testes, sem empacotar
credenciais, planos, estado local ou binário Terraform. O projeto permanece
offline, sem autorização de redistribuição comercial.
