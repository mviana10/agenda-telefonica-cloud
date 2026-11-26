# Agenda Telefônica Cloud

Aplicação web desenvolvida em Python e Flask para gerenciamento de contatos telefônicos, com armazenamento em SQLite e disponibilização dos contatos por meio de um endpoint XML para dispositivos compatíveis.

## Funcionalidades

- Autenticação de administrador.
- Cadastro, edição e exclusão de contatos.
- Organização de contatos por grupos.
- Importação de contatos.
- Geração dinâmica de arquivo XML.
- Proteção do endpoint XML por token de autenticação.
- Armazenamento dos dados em SQLite.

## Tecnologias utilizadas

- Python
- Flask
- SQLite
- XML
- Gunicorn
- Microsoft Azure App Service
- Git e GitHub

## Arquitetura

A aplicação utiliza o Flask como camada de interface e gerenciamento, o SQLite para armazenamento dos contatos e um endpoint XML para disponibilizar os dados aos dispositivos compatíveis.

## Motivação e desenvolvimento

O projeto surgiu a partir da identificação de uma necessidade operacional: simplificar o gerenciamento e a atualização de contatos telefônicos, reduzindo processos manuais e facilitando a disponibilização das informações em dispositivos compatíveis.

A partir desse cenário, desenvolvi uma solução própria utilizando Python, Flask, SQLite e Microsoft Azure, aplicando conhecimentos de desenvolvimento, integração de sistemas e computação em nuvem para transformar uma necessidade prática em uma aplicação funcional.

## Execução local

### 1. Clone o repositório

```bash
git clone URL_DO_REPOSITORIO
cd agenda-telefonica-cloud
```

### 2. Crie e ative um ambiente virtual

```bash
python -m venv venv
source venv/Scripts/activate
```

### 3. Instale as dependências

```bash
pip install -r requirements.txt
```

### 4. Configure as variáveis de ambiente

Antes de iniciar a aplicação, configure:

- `SECRET_KEY`
- `ADMIN_USER`
- `ADMIN_PASS`
- `XML_TOKEN`

Essas variáveis são obrigatórias e devem conter valores próprios, definidos localmente. Não compartilhe credenciais reais.

No Git Bash, por exemplo:

```bash
export SECRET_KEY="sua-chave-local"
export ADMIN_USER="seu-usuario"
export ADMIN_PASS="sua-senha"
export XML_TOKEN="seu-token"
```

### 5. Inicie a aplicação

```bash
python app.py
```

A aplicação estará disponível em:

`http://127.0.0.1:5000`

## Implantação em nuvem

A aplicação foi implantada e validada utilizando o Microsoft Azure App Service, com execução por meio do Gunicorn e configuração de variáveis de ambiente.

## Conhecimentos aplicados

- Desenvolvimento de aplicações web com Python e Flask.
- Manipulação e persistência de dados com SQLite.
- Integração entre sistemas utilizando XML.
- Configuração de variáveis de ambiente.
- Implantação de aplicações no Microsoft Azure.
- Versionamento de código com Git.
