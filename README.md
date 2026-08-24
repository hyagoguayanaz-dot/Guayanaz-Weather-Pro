# Guayanaz Weather PRO

Aplicativo Desktop de Meteorologia para Aviação - **Versão 1.2**

[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.11+-blue)](https://www.python.org/)
[![CustomTkinter](https://img.shields.io/badge/UI-CustomTkinter-2A2A3C)](https://github.com/TomSchimansky/CustomTkinter)

Um aplicativo moderno e elegante para monitoramento de condições meteorológicas (METAR), previsões (TAF) e NOTAMs para pilotos e entusiastas da aviação, desenvolvido com Python e CustomTkinter.

## 📋 Características

- **Consulta METAR decodificada** de qualquer aeroporto do mundo via código ICAO (API CheckWX)
- **Consulta TAF (previsão terminal)** de qualquer aeroporto via AVWX REST API — totalmente funcional
- **Dark Mode moderno** e minimalista com acentos neon
- **Categoria de voo dinâmica** (VFR/MVFR/IFR/LIFR) com cores distintivas
- **Bússola de vento** visual interativa
- **Dashboard interativo** com 6 cartões de métricas
- **Seção de NOTAMs (W.I.P)** — integração AVWX presente, mas requer plano enterprise da API
- **Histórico de buscas** com chips clicáveis
- **Cópia de METAR bruto** com um clique
- **Threading não-bloqueante** para requisições API sem travar a UI
- **Tratamento completo de erros** (timeout, conexão, API inválida)

## 🐛 Changelog

### v1.2 (2026-08-24)
- **NOVA: Seção TAF (Terminal Aerodrome Forecast):** adicionada via AVWX REST API (`https://avwx.rest/api/taf/{icao}`), busca automática junto com METAR e botão de atualização independente. Funciona com a chave fornecida (plano free tem acesso a TAF).
- **NOTAM marcado como W.I.P:** a integração AVWX existe, porém a AVWX exige plano *enterprise* para NOTAMs. Com a chave atual (free) o app exibe mensagem clara de upgrade. Título da seção agora mostra "(W.I.P)".
- **`TAFClient`** novo cliente dedicado; dashboard aceita `taf_client`.

### v1.1 (2026-08-24)
- **NOTAMs via AVWX REST API:** integração com a chave fornecida (`B_AC7r...`) usando o endpoint correto `https://avwx.rest/api/notam/{icao}` com autenticação `Authorization: TOKEN {key}`.
- **Detecção de plano:** quando a chave é de plano *free*, a AVWX retorna `403` informando que NOTAMs exigem plano *enterprise*. O app agora identifica esse caso e exibe mensagem clara de upgrade, em vez de falhar silenciosamente.
- **Fallbacks mantidos:** FAA e AviationWeather.gov como fontes secundárias caso a AVWX esteja indisponível.
- **Chave NOTAM separada** (`NOTAM_API_KEY`) da chave de METAR (CheckWX).

### v1.0 (2026-08-24)
- **Correção crítica de bug (#1):** após consultar um METAR, o próximo não carregava.
  - Causa raiz: a rotina de atualização da UI destruía widgets filhos do card de vento de forma agressiva, invalidando o `wind_info_label` e lançando `TclError` na segunda busca, o que travava a exibição.
  - Solução: container dedicado `wind_compass_container` para a bússola; limpeza agora da bússola apenas; `_update_ui` e `on_complete` protegidos com `try/except` para que falhas pontuais não bloqueiem buscas futuras.
- **NOTAMs:** integração com múltiplas fontes (CheckWX, FAA, AviationWeather) e fallback gracioso quando indisponíveis.
- **Executável Windows** (`dist/Guayanaz Weather PRO.exe`) incluído.

## 🎯 Screenshots

*(Screenshots serão adicionados em breve)*

## 🔧 Instalação

### Pré-requisitos
- Python 3.11 ou superior
- pip package manager
- Windows 10/11 (para compilação do .exe)

### Instalação das dependências
```bash
pip install -r requirements.txt
```

## ▶️ Execução

### Modo desenvolvedor
```bash
python app.py
```

### Executável
O executável Windows está disponível em `dist/Guayanaz Weather PRO.exe`.

## 🔑 Configuração de API
- **METAR:** chave CheckWX em `API_KEY` (app.py)
- **TAF e NOTAM:** chave AVWX em `NOTAM_API_KEY` (app.py)

Para habilitar NOTAMs reais, use uma chave AVWX **enterprise** em `NOTAM_API_KEY`.

## 📄 Licença
Este projeto está licenciado sob a MIT License - veja o arquivo [LICENSE](LICENSE) para detalhes.
