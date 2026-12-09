# Controles de orçamento no planejamento local

Os três controles booleanos de orçamento inicial, previsão mensal e
previsão cumulativa aceitam `true` ou `false`. Omitir um controle
mantém o padrão informativo (`false`). Informar `null` não desativa o
controle em silêncio: o plano deve recusá-lo com diagnóstico na
variável correspondente. `true` continua exigindo um teto positivo e
recusando valores acima dele. Não há mudança nas fórmulas, no controle
de conciliação de serviços ou na natureza local do laboratório.
