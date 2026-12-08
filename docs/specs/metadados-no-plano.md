# Resumo de metadados durante o plano

Os metadados de entrada já são conhecidos depois da validação e devem aparecer no resumo sem exigir uma gravação.

- Em um plano novo, `environment_summary` informa o nome do ambiente, a equipe e o serviço fornecidos.
- Preservar os nomes dos campos, o recurso local e as validações atuais.
- Verificar com `terraform test` usando somente comandos `plan`, sem backend ou provedor externo.
