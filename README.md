# Guayanaz Weather PRO

Aplicativo Desktop de Meteorologia para Aviação - **Versão 1.1**

[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.11+-blue)](https://www.python.org/)
[![CustomTkinter](https://img.shields.io/badge/UI-CustomTkinter-2A2A3C)](https://github.com/TomSchimansky/CustomTkinter)

Um aplicativo moderno e elegante para monitoramento de condições meteorológicas (METAR) e NOTAMs para pilotos e entusiastas da aviação, desenvolvido com Python e CustomTkinter.

## 📋 Características

- **Consulta METAR decodificada** de qualquer aeroporto do mundo via código ICAO (API CheckWX)
- **Dark Mode moderno** e minimalista com acentos neon
- **Categoria de voo dinâmica** (VFR/MVFR/IFR/LIFR) com cores distintivas
- **Bússola de vento** visual interativa
- **Dashboard interativo** com 6 cartões de métricas
- **Seção de NOTAMs** com busca automática (AVWX REST API) e botão de atualização
- **Histórico de buscas** com chips clicáveis
- **Cópia de METAR bruto** com um clique
- **Threading não-bloqueante** para requisições API sem travar a UI
- **Tratamento completo de erros** (timeout, conexão, API inválida)

## 🐛 Changelog

### v1.1 (2026-08-24)
- **NOTAMs via AVWX REST API:** integração com a chave fornecida (`B_AC7r...`) usando o endpoint correto `https://avwx.rest/api/notam/{icao}` com autenticação `Authorization: TOKEN ***`.
- **Detecção de plano:** quando a chave é de plano *free*, a AVWX retorna `403` informando que NOTAMs exigem plano *enterprise*. O app agora identifica esse caso e exibe mensagem clara de upgrade, em vez de falhar silenciosamente.
- **Fallbacks mantidos:** FAA e AviationWeather.gov como fontes secundárias caso a AVWX esteja indisponível.
- **Chave NOTAM separada** (`NOTAM_API_KEY`) da chave de METAR (CheckWX).

### v1.0 (2026-08-24)
- **Correção crítica de bug (#1):** após consultar um METAR, o próximo não carregava.
  - Causa raiz: a rotina de atualização da UI destruía widgets filhos do card de vento de forma agressiva, invalidando o `wind_info_label` e lançando `TclError` na segunda busca, o que travava a exibição.
  - Solução: container dedicado `wind_compass_container` para a bússola; limpeza agora afeta apenas a bússola; `_update_ui` e `on_complete` protegidos com `try/except` para que falhas pontuais não bloqueiem buscas futuras.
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

Para executar em ambiente de desenvolvimento:
```bash
python app.py
```

## 📦 Executável Pronto

O executável já compilado está disponível na pasta `dist/`:
- **Guayanaz Weather PRO.exe** (~35MB)

Para regenerar:
```bash
python build.py
```

## 🖥️ Interface

### Header
- Nome da aplicação com ícone
- Campo de busca ICAO (suporte a tecla ENTER)
- Botões de Buscar e Atualizar
- Chips de histórico de buscas

### Dashboard
| Cartão | Informações |
|--------|-------------|
| 🌬️ Vento | Direção, velocidade, rajadas + bússola visual |
| 👁️ Visibilidade | Distância em metros/milhas |
| ☁️ Teto e Nuvens | FEW, SCT, BKN, OVC + altitudes |
| 🌡️ Temperatura | Temperatura e orvalho em °C |
| 📏 Altimetro | QNH em hPa e inHg |
| ⛈️ Condições | Fenômenos meteorológicos |

### Flight Category Badges
| Categoria | Cor | Condições |
|-----------|-----|----------|
| 🟢 VFR | Verde (#2ECC71) | Boas condições |
| 🔵 MVFR | Azul (#3498DB) | Condições marginárias |
| 🔴 IFR | Vermelho (#E74C3C) | Condições IFR |
| 🟣 LIFR | Magenta (#9B59B6) | Baixa visibilidade |

## 📁 Estrutura do Projeto

```
Guayana Weather Pro/
├── app.py                      # Aplicação principal (código-fonte único)
├── requirements.txt            # Dependências do Python
├── build.py                    # Script de compilação automatizada
├── guayanaz_weather_pro.spec   # Configuração PyInstaller
├── BUILD_INSTRUCTIONS.md       # Instruções detalhadas de build
├── README.md                   # Este arquivo
├── search_history.json         # Histórico de buscas (gerado automaticamente)
└── dist/
    └── Guayanaz Weather PRO.exe # Executável compilado
```

## 🔌 API Integration

Integração com a **CheckWX API** para dados METAR:
- Endpoint: `https://api.checkwx.com/metar/{ICAO}/decoded`
- Autenticação: Cabeçalho `X-API-Key`
- Tratamento de erros: 401 (chave inv�lida), 404 (aeroporto não encontrado)

## 📝 Licença

Este projeto está licenciado sob a licença MIT - veja o arquivo [LICENSE](LICENSE) para detalhes.

---

*Nota: Esta aplicação requer conexão com a internet para buscar dados METAR atualizados.*