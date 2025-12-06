# 📊 Projeto ETL: Indicadores Econômicos e Vínculos Empregatícios (SEDAE)

Source: [Sedae](https://repositorio.seade.gov.br/group/seade-municipios)

**Polars pipeline**
- [Emprego e salário por setor](https://repositorio.seade.gov.br/dataset/emprego-rais-e-arquivos-auxiliares)
- [Indústria](https://repositorio.seade.gov.br/dataset/seade-industria)
- [Códigos CNAE](https://repositorio.seade.gov.br/dataset/codigos-cnae)
- [Municípios](https://repositorio.seade.gov.br/dataset/nomes-codigos-municipios-esp)

**Pandas pipeline**
- [Pesquisa Mensal dos Serviços](https://repositorio.seade.gov.br/dataset/seade-setorial/resource/541260e1-484b-48be-a618-bbaff65cd545?inner_span=True)
- [Pesquisa Industrial Mensal](https://repositorio.seade.gov.br/dataset/seade-setorial/resource/a6494757-d7a9-49ea-a2b6-3b4ea37ad53a?inner_span=True)
- [Pesquisa Mensal do Comércio](https://repositorio.seade.gov.br/dataset/seade-setorial/resource/b400f6c1-8a44-4de5-9879-ead7a88a6ce8?inner_span=True)

Pipeline de dados projetado para processar, transformar e carregar (ETL) arquivos CSV de dados de indicadores econômicos e dados empregatícios do estado de São Paulo em um banco de dados PostgreSQL para posterior construção de dashboards no Power BI.

O projeto utiliza uma arquitetura híbrida escolhendo a ferramenta mais adequada para o volume de dados de cada fonte.

## ⏩ Workflow
1. **Pandas: Pesquisas Mensais**

- Detectar encoding e delimitador correto usando funções do [`utils`](scripts/utils.py)
- Renomear as colunas e transformar em minúsculas
- Arredondar colunas númericas para 2 casas decimais
- Converter `date` para formato de data
- Criar features que calcula a diferença percentual do índice
- Remover colunas não usadas
- Separar cada arquivo por uf
- Criar tabela no PostgreSQL e injetar dados usando `SQLAlchemy` + `Psycopg`

2. **Polars: Empregos e Salários**

- Carrega arquivo:
  - Especifica encoding: `iso-8859-1`
  - Especifica colunas
  - Transformar nomes das colunas para minúsculas
- Transforma:
  - Renomeia nome das colunas
  - Substitui separador decimal de `,` para `.`
  - Substitui códigos por descrição
- Unir Tabelas:
  - Substitui coluna de códigos cnae por descrição
  - Substitui coluna de códigos municípios por nome dos municípios
- Cria tabela e injetar dados usando `SQLAlchemy` e `ADBC`
- Adicionar índices a tabela para otimização

## 🏗 Arquitetura e Decisões Técnicas

**Por que usamos `Pandas` e `Polars`?**

Este projeto adota uma estratégia de "Ferramenta certa para o trabalho certo".

| Característica | Pandas (Scripts de Índices) | Polars (Script de Vínculos) |
| ---|---|---|
| Caso de Uso | Arquivos pequenos/médios (PIM, PMC, PMS) | Arquivos Massivos (>1GB) de Vínculos |
| Estratégia | Eager Execution: Carrega tudo na RAM. Simples e direto | Eager Execution (`pl.read_csv`): Carrega todo o arquivo na memória, mais rápido para datasets médios |
| Performance | Single-threaded (limitado a 1 núcleo de CPU) | Multi-threaded (Rust) e Vetorizado (SIMD) |
| Carga no Banco | to_sql (SQLAlchemy): Confiável e flexível para schemas simples | ADBC (Arrow): Protocolo binário de alta performance para inserção em massa |
| Vantagem | Ecossistema maduro e tipagem rica para séries temporais | Velocidade extrema de leitura e menor consumo de memória RAM |
| Desvantagens | - Lento para grandes volumes<br>- Alto consumo de memória<br>- Sem paralelismo | - `pl.read_csv` perde o benefício do *lazy execution*<br>- Pode estourar memória em arquivos muito grandes<br>- Ecossistema ainda menos maduro que Pandas |

**Destaque da Implementação**
1. Carga Otimizada (ADBC): Utilizamos o driver `adbc-driver-postgresql` para enviar dados binários (Arrow) diretamente ao banco, ignorando o overhead do Python.
2. Resiliência: Implementação de Batch Processing e Wait-for-DB para evitar timeouts e quedas de conexão do PostgreSQL.

## 📂 Estrutura do Projeto

```plaintext
├── data/                   # Arquivos CSV brutos
│
├── scripts/
│   ├── pandas/             # Pipeline para arquivos leves (PIM, PMC, PMS)
│   │   ├── load.py         # Carga via SQLAlchemy/Pandas
│   │   ├── transform.py    # Regras de negócio Pandas
│   │   └── run.py          # Orquestrador Pandas
│   │
│   ├── polars/             # Pipeline para arquivos pesados (Vínculos)
│   │   ├── load.py         # Carga via ADBC (Batch + Transação Manual)
│   │   ├── transform.py    # Eager Execution e Limpeza utilizando Polars
│   │   └── run.py          # Orquestrador Polars
│   │
│   └── utils.py            # Utilitários de encoding e Configurações de Banco de Dados
│
├── docker-compose.yml      # Infraestrutura do Banco (Tuning)
├── Dockerfile              # Configurações do container do Python
├── main.py                 # Execução principal
├── pyproject.toml          # Dependências do projeto
└── README.md               # Documentação
```

## 🚀 Como Executar

1. **Pré-requisitos**
- Docker e Docker Compose instalados.
- Python 3.13+.
- UV (Astral) instalado.

2. **Configuração do Ambiente**
- Crie um arquivo .env na raiz do projeto:
```
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
POSTGRES_DB=sedae_db
POSTGRES_PORT=5432
DB_HOST=localhost
DB_DRIVER=postgresql+psycopg
```

3. **Instalação das Dependências**
```
uv sync
```

4. **Subindo o Banco de Dados e executando os pipelines**
- O `docker-compose.yml` já inclui configurações de tuning (`max_wal_size`, `shared_buffers`) para suportar a carga pesada.
- O script principal [main.py](main.py) orquestra a execução sequencial dos pipelines Pandas e Polars.
```
docker compose up -d
```

## 🛠 Tuning do PostgreSQL (Docker)

Para evitar erros de `"Broken Pipe"` ou `"Checkpoints occurring too frequently"` durante a carga massiva do Polars, o serviço do banco foi configurado com os seguintes parâmetros no docker-compose.yml:

- `max_wal_size=4GB`: Aumenta o buffer de log de escrita de 1GB (padrão) para 4GB. Quando o Polars empura dados muito rápido, ele enche esse 1GB em segundos. O banco entre em pânico, força um checkpoint, e trava a escrita (I/O blocking) para limpar a sujeira.

- `shared_buffers=512MB`: É a memória principal reservada para o Postgres cachear tabelas e índices. 512 MB é considerado um valor "seguro"/suficiente para manter os índices e partes das tabelas de domínio na memória, mas não é alto o suficiente para travar o computador.

- `work_mem=64MB`: Memória para operações de ordenação e joins. Esse valor é por conexão, se tiver 100 usuáro, seriam 6.4GB de RAM. Como é um ambiente controlado (poucas conexões simultâneas), podemos ser generosos para evitar lentidão em `ORDER BY` ou `DISTINCT`.

- `maintenance_work_mem=256MB`: Acelera a criação de índices. Memória usada exclusivamente para tarefas de manutenção, como `CREATE INDEX`, `VACUUM` e `ALTER TABLE`. Criar um índice pode exigir ordenar milhões de linhas. Se a memória for pouca (padrão é 64MB), o Postgres usa o disco (temp files) para ordenar, o que é lento. Com 256MB, ele consegue ordenar grandes blocos na RAM.

- `checkpoint_timeout=10min`: Reduz a frequência de escritas forçadas no disco. O checkpoint acontece por tamanho (WAL cheio) ou por tempo. O padrão é 5 min.

**Perfil do PostgreSQL**

| Configuração | Perfil Padrão | Perfil Atual (Tuned) |
| --- | --- | --- |
| Prioridade | Baixo consumo de recursos | Alta taxa de ingestão (Throughput) |
| Comportamento | Checkpoints frequentes e curtos | Checkpoints raros e longos |
| Risco | Quase zero perda em crash | "Em caso de crash do container, a recuperação demora mais (tem que ler 4GB de logs)" |