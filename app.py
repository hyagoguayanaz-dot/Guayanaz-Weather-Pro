#!/usr/bin/env python3
"""
Guayanaz Weather PRO - Aplicação Desktop de Meteorologia para Aviação
Desenvolvido com CustomTkinter - Dark Mode Moderno e Minimalista
Integração com API CheckWX para dados METAR decodificados
"""

__version__ = "1.1.1"

import customtkinter as ctk
from tkinter import ttk
import requests
import threading
import webbrowser
import json
import os
from datetime import datetime
import tkinter as tk
from tkinter import messagebox
import math
from PIL import Image, ImageDraw, ImageFont

# Configurações globais da API
API_KEY = "c59d4cb8993449129e08a5e7d77da065"  # CheckWX (METAR)
NOTAM_API_KEY = "B_AC7rLAZLzQ46sEUIhLxkF0p1UCuS27t76Sj8nEVyU"  # AVWX REST API (NOTAMs)
BASE_URL = "https://api.checkwx.com/metar/"
HISTORY_FILE = "search_history.json"

# Configurações de cores modernas - Dark Theme
COLORS = {
    "bg_dark": "#121212",
    "bg_card": "#1E1E2E",
    "bg_element": "#2A2A3C",
    "text_primary": "#FFFFFF",
    "text_secondary": "#B0B0C0",
    "accent_primary": "#6366F1",  # Indigo
    "accent_secondary": "#8B5CF6",  # Violet
    "accent_tertiary": "#06B6D4",  # Cyan
    "vfr_green": "#2ECC71",
    "mvfr_blue": "#3498DB",
    "ifr_red": "#E74C3C",
    "lifr_magenta": "#9B59B6",
    "success": "#10B981",
    "warning": "#F59E0B",
    "error": "#EF4444",
    "border": "#374151",
    "shadow": "#00000040"
}

# Configuração do CustomTkinter
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")
import tkinter.font as tkfont

ASSETS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
FA_FONT_PATH = os.path.join(ASSETS_DIR, "fa-solid-900.otf")

# Mapa de glyphs Font Awesome 6 Solid (codigo unicode)
FA_GLYPHS = {
    "wind": "\uf72e", "eye": "\uf06e", "cloud": "\uf0c2", "temperature": "\uf2c7",
    "gauge": "\uf624", "bolt": "\uf0e7", "plane": "\uf072", "plane-departure": "\uf875",
    "search": "\uf002", "rotate": "\uf021", "sun": "\uf185", "moon": "\uf186",
    "circle-info": "\uf05a", "location": "\uf3c5", "cloud-sun": "\uf6c4",
    "cloud-showers": "\uf73d", "water": "\uf773", "copy": "\uf0c5", "clock": "\uf017",
}

class ThemeManager:
    """Gerencia temas claro/escuro e fornece cores atuais."""

    DARK = {
        "bg_dark": "#121212", "bg_card": "#1E1E2E", "bg_element": "#2A2A3C",
        "text_primary": "#FFFFFF", "text_secondary": "#B0B0C0",
        "accent_primary": "#6366F1", "accent_secondary": "#8B5CF6",
        "accent_tertiary": "#06B6D4", "border": "#374151",
    }
    LIGHT = {
        "bg_dark": "#F1F5F9", "bg_card": "#FFFFFF", "bg_element": "#E2E8F0",
        "text_primary": "#1F2937", "text_secondary": "#64748B",
        "accent_primary": "#4F46E5", "accent_secondary": "#7C3AED",
        "accent_tertiary": "#0891B2", "border": "#CBD5E1",
    }

    def __init__(self):
        self.mode = "dark"

    def is_dark(self):
        return self.mode == "dark"

    def colors(self):
        return self.DARK if self.mode == "dark" else self.LIGHT

    def get(self, key):
        return self.colors().get(key, "#000000")

    def toggle(self):
        self.mode = "light" if self.mode == "dark" else "dark"
        ctk.set_appearance_mode(self.mode)
        return self.mode

    # Cores de categoria mantidas em ambos os temas
    VFR = "#2ECC71"
    MVFR = "#3498DB"
    IFR = "#E74C3C"
    LIFR = "#9B59B6"


class IconFactory:
    """Gera imagens de icones Font Awesome 6 Solid via Pillow (CTkImage)."""

    _img_cache = {}

    @classmethod
    def glyph(cls, name):
        return FA_GLYPHS.get(name, "")

    @classmethod
    def image(cls, name, size=18, color="#6366F1"):
        """Retorna um CTkImage do glyph `name` com tamanho e cor."""
        key = (name, size, color)
        if key in cls._img_cache:
            return cls._img_cache[key]
        try:
            font = ImageFont.truetype(FA_FONT_PATH, int(size * 1.4))
            # Canvas maior para acomodar o glyph
            pad = int(size * 0.3)
            img = Image.new("RGBA", (size + pad * 2, size + pad * 2), (0, 0, 0, 0))
            draw = ImageDraw.Draw(img)
            # Converte cor hex em RGB
            col = color.lstrip("#")
            r, g, b = int(col[0:2], 16), int(col[2:4], 16), int(col[4:6], 16)
            draw.text((pad, pad), cls.glyph(name), font=font, fill=(r, g, b, 255))
            ctk_img = ctk.CTkImage(light_image=img, dark_image=img, size=(size, size))
            cls._img_cache[key] = ctk_img
            return ctk_img
        except Exception as e:
            print(f"[WARN] Falha ao gerar icone {name}: {e}")
            return None




class METARClient:
    """Cliente para integração com a API CheckWX"""
    
    def __init__(self, api_key):
        self.api_key = api_key
        self.base_url = "https://api.checkwx.com/metar/"
        self.headers = {
            "X-API-Key": self.api_key,
            "Content-Type": "application/json"
        }
        self.timeout = 10
    
    def get_metar(self, icao_code):
        """
        Busca dados METAR decodificados para um código ICAO específico
        Retorna: (dados_decodificados, erro)
        """
        icao_code = icao_code.strip().upper()
        
        if not icao_code or len(icao_code) != 4:
            return None, "Código ICAO inválido. Use 4 caracteres (ex: SBGR)"
        
        url = f"{self.base_url}{icao_code}/decoded"
        
        try:
            response = requests.get(
                url, 
                headers=self.headers, 
                timeout=self.timeout
            )
            
            if response.status_code == 200:
                data = response.json()
                # A API retorna os dados dentro de data[0]
                if "data" in data and len(data["data"]) > 0:
                    return data["data"][0], None
                elif "results" in data and data["results"] > 0 and "data" in data:
                    return data["data"][0], None
                else:
                    return None, f"Nenhum dado METAR encontrado para {icao_code}."
            elif response.status_code == 401:
                return None, "Erro de autenticação (401). Chave API inválida."
            elif response.status_code == 404:
                return None, f"Aeroporto {icao_code} não encontrado (404)."
            else:
                return None, f"Erro HTTP {response.status_code}: {response.text}"
                
        except requests.exceptions.Timeout:
            return None, "Tempo de requisição esgotado. Verifique sua conexão."
        except requests.exceptions.ConnectionError:
            return None, "Erro de conexão. Verifique sua internet."
        except requests.exceptions.RequestException as e:
            return None, f"Erro na requisição: {str(e)}"
        except json.JSONDecodeError:
            return None, "Erro ao processar resposta da API."


class NOTAMClient:
    """Cliente para obter NOTAMs de aeroportos via AVWX REST API.

    Fonte primaria: AVWX REST API (https://avwx.rest) - endpoint /api/notam/{icao}
    Autenticacao: header "Authorization: TOKEN {key}"

    NOTA: o acesso a NOTAMs na AVWX exige plano enterprise. Com uma chave de
    plano free, a API retorna 403 informando que o plano deve ser enterprise.
    Nesse caso, exibimos uma mensagem clara ao usuario.
    """

    def __init__(self, api_key):
        self.api_key = api_key
        self.base_url = "https://avwx.rest/api"
        self.headers = {
            "Authorization": f"TOKEN {self.api_key}",
            "Content-Type": "application/json"
        }
        self.timeout = 20

    def get_notams(self, icao_code):
        """Busca NOTAMs para um codigo ICAO. Retorna: (lista, erro)."""
        icao_code = icao_code.strip().upper()

        if not icao_code or len(icao_code) != 4:
            return None, "Codigo ICAO invalido. Use 4 caracteres (ex: SBGR)"

        # Tentativa principal: AVWX REST API
        notams, error, plan_blocked = self._fetch_from_avwx(icao_code)
        if plan_blocked:
            # Plano free nao tem acesso a NOTAMs - exibe apenas W.I.P
            return [], "W.I.P"
        if notams and len(notams) > 0:
            return notams, None

        # Fallbacks (fontes publicas, podem estar indisponiveis neste ambiente)
        notams, error = self._fetch_from_faa(icao_code)
        if notams and len(notams) > 0:
            return notams, None

        notams, error = self._fetch_from_aviation_weather(icao_code)
        if notams and len(notams) > 0:
            return notams, None

        return [], "NOTAMs temporariamente indisponiveis para este aeroporto. Tente novamente mais tarde."

    def _fetch_from_avwx(self, icao_code):
        """Tenta obter NOTAMs da AVWX REST API.

        Retorna: (lista_de_notams, erro, plano_bloqueado)
        """
        url = f"{self.base_url}/notam/{icao_code}"
        try:
            response = requests.get(url, headers=self.headers, timeout=self.timeout)
        except Exception:
            return [], "Erro de conexao com AVWX", False

        if response.status_code == 200:
            try:
                data = response.json()
                notams = data.get("data", [])
                if isinstance(notams, list) and len(notams) > 0:
                    return self._parse_avwx(notams), None, False
                return [], "Nenhum NOTAM ativo para este aeroporto", False
            except (json.JSONDecodeError, ValueError):
                return [], "Resposta invalida da AVWX", False

        if response.status_code == 403:
            # Plano free sem acesso a NOTAMs
            return [], "Plano sem acesso a NOTAMs", True

        return [], f"AVWX retornou status {response.status_code}", False

    def _parse_avwx(self, raw_list):
        """Converte a lista 'data' da AVWX em dicionarios de NOTAM."""
        notams = []
        for item in raw_list:
            if isinstance(item, str):
                notams.append({"raw": item, "decoded": self._decode_notam(item)})
            elif isinstance(item, dict):
                body = item.get("body") or item.get("raw_text") or item.get("raw") or ""
                notams.append({"raw": body, "decoded": self._decode_notam(body)})
        return notams

    def _decode_notam(self, raw_notam):
        """Decoder simples de NOTAM - extrai componentes chave."""
        import re
        decoded = {"number": "", "series": "", "icao": "", "content": raw_notam, "type": "N/A"}
        if raw_notam:
            match = re.search(r'([A-Z])(\d+)/(\d+)', raw_notam)
            if match:
                decoded["series"] = match.group(1)
                decoded["number"] = f"{match.group(1)}{match.group(2)}/{match.group(3)}"
            if "RWY" in raw_notam or "RW" in raw_notam:
                decoded["type"] = "Pista"
            elif "TAXIWAY" in raw_notam or "TWY" in raw_notam:
                decoded["type"] = "Taxiway"
            elif "AIRSPACE" in raw_notam or "AD" in raw_notam:
                decoded["type"] = "Espaco Aereo"
            elif "OBSTACLE" in raw_notam or "OBST" in raw_notam:
                decoded["type"] = "Obstaculo"
        return decoded

    def _fetch_from_faa(self, icao_code):
        """Fallback: FAA NOTAM API (pode nao estar acessivel neste ambiente)."""
        urls_to_try = [
            f"http://soa.smext.faa.gov/asws/api/notam/retrieval?icaoIdent={icao_code}&numberOfBooleans=0",
            f"https://soa.smext.faa.gov/asws/api/notam/retrieval?icaoIdent={icao_code}",
            f"https://notamsearch.faa.gov/api/notam/retrieve?icaoIdent={icao_code}",
        ]
        for url in urls_to_try:
            try:
                response = requests.get(url, headers={"Accept": "application/json"}, timeout=self.timeout)
                if response.status_code == 200:
                    return self._parse_notams_generic(response.json()), None
            except Exception:
                continue
        return None, "FAA NOTAM service unavailable"

    def _fetch_from_aviation_weather(self, icao_code):
        """Fallback: AviationWeather.gov (pode nao estar acessivel neste ambiente)."""
        try:
            url = f"https://aviationweather.gov/cgi-bin/data/notams.php?ids={icao_code}"
            response = requests.get(url, timeout=self.timeout, verify=False)
            if response.status_code == 200 and len(response.text) > 0:
                return self._parse_notam_xml(response.text), None
        except Exception:
            pass
        return None, "AviationWeather NOTAM service unavailable"

    def _parse_notams_generic(self, content):
        notams = []
        if isinstance(content, list):
            for item in content:
                if isinstance(item, str):
                    notams.append({"raw": item, "decoded": self._decode_notam(item)})
                elif isinstance(item, dict):
                    body = item.get("raw_text", item.get("raw", ""))
                    notams.append({"raw": body, "decoded": self._decode_notam(body)})
        return notams

    def _parse_notam_xml(self, content):
        """Parse NOTAM data from XML/HTML content (fallback)."""
        import re
        notams = []
        if isinstance(content, str):
            notam_pattern = re.findall(r'NOTAM\s*[^<]*', content, re.IGNORECASE)
            if notam_pattern:
                for notam in notam_pattern:
                    notams.append({"raw": notam.strip(), "decoded": self._decode_notam(notam.strip())})
        return notams

class TAFClient:
    """Cliente para obter TAF (Terminal Aerodrome Forecast) via AVWX REST API.

    Endpoint: https://avwx.rest/api/taf/{icao}
    Autenticacao: header "Authorization: TOKEN {key}"
    """

    def __init__(self, api_key):
        self.api_key = api_key
        self.base_url = "https://avwx.rest/api/taf"
        self.headers = {
            "Authorization": f"TOKEN {self.api_key}",
            "Content-Type": "application/json"
        }
        self.timeout = 20

    def get_taf(self, icao_code):
        """Busca TAF para um codigo ICAO. Retorna: (dict_taf, erro)."""
        icao_code = icao_code.strip().upper()
        if not icao_code or len(icao_code) != 4:
            return None, "Codigo ICAO invalido. Use 4 caracteres (ex: SBGR)"

        url = f"{self.base_url}/{icao_code}"
        try:
            response = requests.get(url, headers=self.headers, timeout=self.timeout)
        except requests.exceptions.RequestException:
            return None, "Erro de conexao com AVWX (TAF)"

        if response.status_code == 200:
            try:
                data = response.json()
                raw = data.get("raw", "")
                if not raw:
                    return None, "Nenhum TAF disponivel para este aeroporto"
                return data, None
            except (json.JSONDecodeError, ValueError):
                return None, "Resposta invalida da AVWX (TAF)"
        elif response.status_code == 401:
            return None, "Chave de API invalida (TAF)"
        elif response.status_code == 404:
            return None, "Estacao nao encontrada (TAF)"
        else:
            return None, f"AVWX retornou status {response.status_code} (TAF)"


class SearchHistory:
    """Gerencia o histórico de buscas recentes"""
    
    def __init__(self, filename=HISTORY_FILE):
        self.filename = os.path.join(os.path.dirname(__file__), filename)
        self.history = self._load_history()
    
    def _load_history(self):
        """Carrega o histórico de buscas do arquivo"""
        try:
            if os.path.exists(self.filename):
                with open(self.filename, 'r') as f:
                    return json.load(f)
        except (json.JSONDecodeError, IOError):
            pass
        return []
    
    def _save_history(self):
        """Salva o histórico de buscas no arquivo"""
        try:
            with open(self.filename, 'w') as f:
                json.dump(self.history[:10], f, indent=2)
        except IOError:
            pass
    
    def add(self, icao_code):
        """Adiciona um código ICAO ao histórico"""
        icao_code = icao_code.strip().upper()
        if icao_code in self.history:
            self.history.remove(icao_code)
        self.history.insert(0, icao_code)
        self._save_history()
    
    def get_history(self):
        """Retorna a lista de códigos ICAO pesquisados"""
        return self.history


class FlightCategoryBadge(ctk.CTkFrame):
    """Badge visual para categoria de voo com cores dinâmicas"""
    
    CATEGORY_COLORS = {
        "VFR": COLORS["vfr_green"],
        "MVFR": COLORS["mvfr_blue"],
        "IFR": COLORS["ifr_red"],
        "LIFR": COLORS["lifr_magenta"]
    }
    
    CATEGORY_DESCRIPTIONS = {
        "VFR": "VFR - Boas condições de voo",
        "MVFR": "MVFR - Condições margináveis",
        "IFR": "IFR - Condições de IFR",
        "LIFR": "LIFR - Baixa visibilidade"
    }
    
    def __init__(self, parent, category):
        super().__init__(parent, corner_radius=8, border_width=0)
        self.category = category.upper()
        color = self.CATEGORY_COLORS.get(self.category, COLORS["accent_primary"])
        
        self.configure(fg_color=color)
        
        label = ctk.CTkLabel(
            self, 
            text=self.category,
            font=("Segoe UI", 16, "bold"),
            text_color=COLORS["bg_dark"]
        )
        label.pack(padx=16, pady=8)
    
    def get_description(self):
        """Retorna a descrição da categoria de voo"""
        return self.CATEGORY_DESCRIPTIONS.get(self.category, "Desconhecido")


class WindCompass(ctk.CTkFrame):
    """Indicador visual de direção do vento (bússola)"""
    
    def __init__(self, parent, direction=0, speed=0, gust=0):
        super().__init__(parent, corner_radius=10, fg_color=COLORS["bg_element"])
        self.direction = direction
        self.speed = speed
        self.gust = gust
        self._build_ui()
    
    def _build_ui(self):
        """Constrói a interface da bússola do vento"""
        # Frame principal
        main_frame = ctk.CTkFrame(self, fg_color="transparent")
        main_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Canvas para a bússola
        self.canvas = tk.Canvas(
            main_frame,
            width=120,
            height=120,
            bg=COLORS["bg_element"],
            highlightthickness=0
        )
        self.canvas.pack(side="left", padx=(0, 15))
        
        self._draw_compass()
        
        # Informações do vento
        info_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        info_frame.pack(side="left", fill="y")
        
        ctk.CTkLabel(
            info_frame,
            text=f"{self.speed} nós",
            font=("Segoe UI", 14, "bold"),
            text_color=COLORS["text_primary"]
        ).pack(anchor="w")
        
        if self.gust > 0:
            ctk.CTkLabel(
                info_frame,
                text=f"Rajada: {self.gust} nós",
                font=("Segoe UI", 11),
                text_color=COLORS["text_secondary"]
            ).pack(anchor="w")
    
    def _draw_compass(self):
        """Desenha a bússola com a direção do vento"""
        cx, cy, radius = 60, 60, 50
        
        # Círculo externo
        self.canvas.create_oval(
            cx - radius, cy - radius,
            cx + radius, cy + radius,
            fill=COLORS["bg_card"],
            outline=COLORS["border"],
            width=2
        )
        
        # Pontos cardeais
        cardinal_points = [
            (cx, cy - radius + 8, "N", 0),
            (cx + radius - 8, cy, "E", 90),
            (cx, cy + radius - 8, "S", 180),
            (cx - radius + 8, cy, "W", 270)
        ]
        
        for x, y, label, angle in cardinal_points:
            self.canvas.create_text(
                x, y, text=label,
                fill=COLORS["text_secondary"],
                font=("Segoe UI", 9, "bold")
            )
        
        # Seta do vento
        angle_rad = math.radians(self.direction - 90)
        arrow_length = radius - 15
        tip_x = cx + arrow_length * math.cos(angle_rad)
        tip_y = cy + arrow_length * math.sin(angle_rad)
        
        # Desenha a seta
        self.canvas.create_line(
            cx, cy, tip_x, tip_y,
            fill=COLORS["accent_tertiary"],
            width=3
        )
        
        # Ponta da seta
        self.canvas.create_polygon(
            tip_x, tip_y,
            tip_x - 6, tip_y - 6,
            tip_x - 6, tip_y + 6,
            fill=COLORS["accent_tertiary"]
        )


class TAFDecoder:
    """Decodificador de TAF baseado na resposta estruturada da AVWX REST API.

    A AVWX ja retorna o TAF decodificado em taf['forecast']: uma lista de
    periodos, cada um com vento, visibilidade, nuvens, regras de voo e temperaturas.
    """

    @staticmethod
    def extract_wind(period):
        """Extrai vento de um periodo de forecast."""
        try:
            wd = period.get("wind_direction") or {}
            ws = period.get("wind_speed") or {}
            wg = period.get("wind_gust") or {}
            direction = wd.get("value")
            speed = ws.get("value")
            gust = wg.get("value")
            if direction is None or speed is None:
                return None
            direction_text = "Variavel" if not direction else f"{direction}°"
            return {
                "direction": direction or 0,
                "direction_text": direction_text,
                "speed": speed,
                "gust": gust
            }
        except (KeyError, AttributeError, TypeError):
            return None

    @staticmethod
    def extract_visibility(period):
        """Extrai visibilidade de um periodo de forecast."""
        try:
            vis = period.get("visibility") or {}
            value = vis.get("value")
            if value is None:
                return None
            if value == 9999:
                return {"distance": "10+ km", "unit": "km", "text": "10+ km"}
            return {"distance": value, "unit": "m", "text": str(value)}
        except (KeyError, AttributeError, TypeError):
            return None

    @staticmethod
    def extract_clouds(period):
        """Extrai nuvens de um periodo de forecast."""
        try:
            clouds = period.get("clouds") or []
            result = []
            for c in clouds:
                result.append({
                    "type": c.get("type", ""),
                    "altitude": c.get("altitude", 0) * 100,
                    "altitude_text": f"{c.get('altitude', 0) * 100}ft"
                })
            return result
        except (KeyError, AttributeError, TypeError):
            return None

    @staticmethod
    def extract_temperatures(taf):
        """Extrai temperaturas minimas/maximas do TAF (fora dos periodos)."""
        try:
            mins = taf.get("min_temp") or {}
            maxs = taf.get("max_temp") or {}
            return {
                "min": mins.get("repr"),
                "max": maxs.get("repr")
            }
        except (KeyError, AttributeError, TypeError):
            return None

    @staticmethod
    def decode_period(period):
        """Retorna um ditc legivel de um periodo de forecast."""
        try:
            ptype = period.get("type", "")
            start = period.get("start_time", {}).get("repr", "")
            end = period.get("end_time", {}).get("repr", "")
            wind = TAFDecoder.extract_wind(period)
            vis = TAFDecoder.extract_visibility(period)
            clouds = TAFDecoder.extract_clouds(period)
            rules = period.get("flight_rules", "")
            return {
                "type": ptype,
                "start": start,
                "end": end,
                "wind_text": f"{wind['speed']} nós ({wind['direction_text']})" if wind else "N/D",
                "vis_text": f"{vis['distance']} {vis['unit']}" if vis else "N/D",
                "clouds_text": ", ".join([f"{c['type']} {c['altitude_text']}" for c in (clouds or [])]) or "N/D",
                "rules": rules
            }
        except (KeyError, AttributeError, TypeError):
            return None


class METARDecoder:
    """Decodificador e extrator de dados METAR baseado no formato da API CheckWX"""
    
    CLOUD_TYPES = {
        "FEW": "Poucas nuvens",
        "SCT": "Nuvens dispersas",
        "BKN": "Nuvens quebradas",
        "OVC": "Céu encoberto",
        "SKC": "Céu claro"
    }
    
    @staticmethod
    def extract_wind(data):
        """Extrai dados de vento do METAR decodificado"""
        try:
            wind_data = data.get("wind", {})
            
            direction = wind_data.get("degrees", 0)
            direction_text = wind_data.get("direction", str(direction))
            
            speed = wind_data.get("speed_kts", 0)
            # Tenta outros campos de velocidade se speed_kts não existir
            if not speed:
                speed = wind_data.get("speed", {}).get("value", 0)
            
            # Rajadas (gusts) - não todos os METARs têm
            gust = wind_data.get("gust_kts", 0)
            if not gust:
                gust = wind_data.get("gust", {}).get("value", 0)
            
            return {
                "direction": direction if direction else 0,
                "direction_text": direction_text,
                "speed": speed,
                "gust": gust,
                "speed_unit": "KT"
            }
        except (KeyError, AttributeError, TypeError):
            return None
    
    @staticmethod
    def extract_visibility(data):
        """Extrai dados de visibilidade"""
        try:
            vis_data = data.get("visibility", {})
            
            # Tenta diferentes formatos
            distance_meters = vis_data.get("meters", 0)
            distance_miles = vis_data.get("miles", 0)
            text = vis_data.get("text", "")
            
            # Usa metros como padrão se disponível
            if distance_meters:
                distance = distance_meters
                unit = "m"
            elif distance_miles:
                distance = distance_miles
                unit = "SM"
            else:
                distance = 0
                unit = "m"
            
            return {
                "distance": distance,
                "unit": unit,
                "text": text if text else f"{distance} {unit}"
            }
        except (KeyError, AttributeError, TypeError):
            return None
    
    @staticmethod
    def extract_clouds(data):
        """Extrai dados de teto e nuvens"""
        try:
            clouds = data.get("clouds", [])
            ceiling = data.get("ceiling", {})
            
            result = []
            
            # Processa nuvens listadas
            if clouds:
                for cloud in clouds:
                    cloud_type = cloud.get("code", "")
                    altitude = cloud.get("feet", 0)
                    
                    result.append({
                        "type": cloud_type,
                        "type_name": METARDecoder.CLOUD_TYPES.get(cloud_type, cloud_type),
                        "altitude": altitude,
                        "altitude_text": f"{altitude} pés" if altitude else "N/D"
                    })
            
            # Se não houver nuvens, mas tiver ceiling
            if not result and ceiling:
                cloud_type = ceiling.get("code", "")
                altitude = ceiling.get("feet", 0)
                result.append({
                    "type": cloud_type,
                    "type_name": METARDecoder.CLOUD_TYPES.get(cloud_type, cloud_type),
                    "altitude": altitude,
                    "altitude_text": f"{altitude} pés" if altitude else "N/D"
                })
            
            # Se não houver nada, céu claro
            if not result:
                result.append({
                    "type": "SKC",
                    "type_name": "Céu claro",
                    "altitude": 0,
                    "altitude_text": "Céu claro"
                })
            
            return result
        except (KeyError, AttributeError, TypeError):
            return []
    
    @staticmethod
    def extract_temperature(data):
        """Extrai temperatura e ponto de orvalho"""
        try:
            temp = data.get("temperature", {}).get("celsius", 0)
            dew_point = data.get("dewpoint", {}).get("celsius", 0)
            
            return {
                "temperature": temp,
                "dew_point": dew_point,
                "unit": "C"
            }
        except (KeyError, AttributeError, TypeError):
            return None
    
    @staticmethod
    def extract_altimeter(data):
        """Extrai pressão/atmosfera (altímetro QNH)"""
        try:
            barometer = data.get("barometer", {})
            
            pressure_hpa = barometer.get("hpa", 0)
            if not pressure_hpa:
                pressure_hpa = barometer.get("mb", 0)
            
            pressure_inhg = barometer.get("hg", 0)
            
            # Calcula inHg se não estiver diretamente disponível
            if not pressure_inhg and pressure_hpa:
                pressure_inhg = round(pressure_hpa * 0.02953, 2)
            
            # Texto formatado
            if pressure_hpa:
                text = f"Q{int(pressure_hpa)}"
            else:
                text = "N/D"
            
            return {
                "pressure_hpa": pressure_hpa,
                "pressure_inhg": pressure_inhg,
                "text": text
            }
        except (KeyError, AttributeError, TypeError):
            return None
    
    @staticmethod
    def extract_weather_conditions(data):
        """Extrai condições meteorológicas"""
        try:
            # A API CheckWX pode não ter um campo weather para todas as condições
            # Vamos tentar extrair do raw_text se necessário
            conditions = []
            
            weather = data.get("weather", [])
            if weather:
                for condition in weather:
                    cond_code = condition.get("code", "")
                    cond_text = condition.get("text", cond_code)
                    conditions.append({
                        "code": cond_code,
                        "description": cond_text
                    })
            
            # Se não houver condições, significa tempo limpo
            if not conditions:
                conditions.append({
                    "code": "NONE",
                    "description": "Sem condições adversas"
                })
            
            return conditions
        except (KeyError, AttributeError, TypeError):
            return []
    
    @staticmethod
    def extract_flight_category(data):
        """Extrai categoria de voo"""
        try:
            category = data.get("flight_category", "")
            return category.upper() if category else None
        except (KeyError, AttributeError, TypeError):
            return None
    
    @staticmethod
    def extract_airport_info(data):
        """Extrai informações do aeroporto"""
        try:
            station = data.get("station", {})
            observed = data.get("observed", "")
            
            name = station.get("name", "Desconhecido")
            icao = station.get("icao", "")
            iata = station.get("iata", "")
            location = station.get("location", "")
            
            # Parse da data de observação
            local_time = ""
            utc_time = ""
            if observed:
                try:
                    # Formato: 2026-08-24T17:00:00Z
                    dt = datetime.fromisoformat(observed.replace('Z', '+00:00'))
                    utc_time = dt.strftime("%Y-%m-%d %H:%M UTC")
                    
                    # Tenta converter para hora local - usando um offset genérico
                    # Em produção, usaria o fuso horário do local
                    local_time = dt.strftime("%Y-%m-%d %H:%M UTC")
                except:
                    local_time = observed
                    utc_time = observed
            
            return {
                "icao": icao,
                "iata": iata,
                "name": name,
                "location": location,
                "local_time": local_time,
                "utc_time": utc_time
            }
        except (KeyError, AttributeError, TypeError):
            return None
    
    @staticmethod
    def get_raw_metar(data):
        """Extrai o METAR bruto"""
        try:
            return data.get("raw_text", "") or data.get("raw", "")
        except (KeyError, AttributeError, TypeError):
            return ""


class WeatherDashboard(ctk.CTkFrame):
    """Painel principal do dashboard meteorológico"""
    
    def __init__(self, parent, api_client, notam_client, taf_client, history, theme):
        super().__init__(parent, fg_color=COLORS["bg_dark"])
        self.api_client = api_client
        self.notam_client = notam_client
        self.taf_client = taf_client
        self.history = history
        self.theme = theme
        self.current_data = None
        self.current_notams = None
        self._build_ui()
    
    def _build_ui(self):
        """Constrói a interface do dashboard"""
        # Scroll frame principal
        self.scroll_frame = ctk.CTkScrollableFrame(self)
        self.scroll_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Header
        self._build_header(self.scroll_frame)
        
        # Espaçamento
        ctk.CTkLabel(self.scroll_frame, text="", font=("Segoe UI", 5)).pack()
        
        # Card principal de status de voo
        self._build_flight_status_card(self.scroll_frame)
        
        # Espaçamento
        ctk.CTkLabel(self.scroll_frame, text="", font=("Segoe UI", 10)).pack()
        
        # Grid de cartões
        self._build_metrics_grid(self.scroll_frame)
        
        # Espaçamento
        ctk.CTkLabel(self.scroll_frame, text="", font=("Segoe UI", 10)).pack()
        
        # Seção de NOTAMs
        self._build_notam_section(self.scroll_frame)
        
        # Espaçamento
        ctk.CTkLabel(self.scroll_frame, text="", font=("Segoe UI", 10)).pack()
        
        # Seção de TAF
        self._build_taf_section(self.scroll_frame)
        
        # Rodapé com METAR bruto
        self._build_footer(self.scroll_frame)
    
    def _build_header(self, parent):
        """Constrói o header da aplicação"""
        header_frame = ctk.CTkFrame(parent, fg_color=COLORS["bg_element"], corner_radius=12)
        header_frame.pack(fill="x", pady=(0, 10))
        
        # Linha 1: Título e ícone
        top_row = ctk.CTkFrame(header_frame, fg_color="transparent")
        top_row.pack(fill="x", padx=20, pady=(15, 5))
        
        # Ícone estilizado (Font Awesome cloud-sun)
        self.header_icon = ctk.CTkLabel(
            top_row,
            text="",
            image=IconFactory.image("cloud-sun", size=26, color=COLORS["accent_primary"]),
            fg_color="transparent"
        )
        self.header_icon.pack(side="left", padx=(0, 10))
        
        # Título
        title_label = ctk.CTkLabel(
            top_row,
            text="Guayanaz Weather PRO",
            font=("Segoe UI", 20, "bold"),
            text_color=COLORS["accent_primary"]
        )
        title_label.pack(side="left")
        
        # Subtítulo
        subtitle = ctk.CTkLabel(
            top_row,
            text="Meteorologia para Aviação",
            font=("Segoe UI", 11),
            text_color=COLORS["text_secondary"]
        )
        subtitle.pack(side="left", padx=(10, 0))
        
        # Spacer
        ctk.CTkLabel(top_row, text="", fg_color="transparent").pack(side="right", expand=True)
        
        # Botão de toggle de tema (sol/lua)
        self.theme_btn = ctk.CTkButton(
            top_row,
            text="",
            image=IconFactory.image("moon", size=18, color=COLORS["text_primary"]),
            width=40,
            height=40,
            fg_color=COLORS["bg_card"],
            hover_color=COLORS["accent_primary"],
            border_width=1,
            border_color=COLORS["border"],
            command=self._toggle_theme
        )
        self.theme_btn.pack(side="right", padx=(10, 0))
        
        # Linha 2: Campo de busca e botões
        search_row = ctk.CTkFrame(header_frame, fg_color="transparent")
        search_row.pack(fill="x", padx=20, pady=(0, 15))
        
        # Campo de busca ICAO
        self.icao_entry = ctk.CTkEntry(
            search_row,
            placeholder_text="Digite o código ICAO (ex: SBGR, KJFK)",
            font=("Segoe UI", 12),
            height=40,
            width=300
        )
        self.icao_entry.pack(side="left", padx=(0, 10))
        self.icao_entry.bind("<Return>", self._on_search)
        
        # Botão de busca (com ícone)
        self.search_btn = ctk.CTkButton(
            search_row,
            text=" Buscar",
            image=IconFactory.image("search", size=16, color="#FFFFFF"),
            font=("Segoe UI", 11, "bold"),
            height=40,
            width=120,
            fg_color=COLORS["accent_primary"],
            hover_color=COLORS["accent_secondary"],
            command=self._on_search
        )
        self.search_btn.pack(side="left", padx=(0, 10))
        
        # Botão de refresh (com ícone)
        self.refresh_btn = ctk.CTkButton(
            search_row,
            text=" Atualizar",
            image=IconFactory.image("rotate", size=16, color=COLORS["text_primary"]),
            font=("Segoe UI", 11, "bold"),
            height=40,
            width=120,
            fg_color=COLORS["bg_card"],
            hover_color=COLORS["accent_primary"],
            border_width=1,
            border_color=COLORS["border"],
            command=self._on_refresh
        )
        self.refresh_btn.pack(side="left")
        
        # Histórico de buscas
        history_row = ctk.CTkFrame(header_frame, fg_color="transparent")
        history_row.pack(fill="x", padx=20, pady=(0, 15))
        
        history_label = ctk.CTkLabel(
            history_row,
            text="Pesquisas recentes:",
            font=("Segoe UI", 10),
            text_color=COLORS["text_secondary"]
        )
        history_label.pack(side="left", padx=(0, 10))
        
        # Chips de histórico
        self.history_frame = ctk.CTkFrame(history_row, fg_color="transparent")
        self.history_frame.pack(side="left", fill="x", expand=True)
        
        self._update_history_chips()
    
    def _toggle_theme(self):
        """Alterna entre modo claro e escuro e reaplica as cores."""
        mode = self.theme.toggle()
        self._apply_theme()
    
    def _apply_theme(self):
        """Reaplica as cores do tema atual em todos os widgets do dashboard."""
        c = self.theme.colors()
        # Atualiza cores base
        self.configure(fg_color=c["bg_dark"])
        self.scroll_frame.configure(fg_color=c["bg_dark"])
        try:
            self.header_icon.configure(image=IconFactory.image("cloud-sun", size=26, color=c["accent_primary"]))
            self.theme_btn.configure(image=IconFactory.image("sun" if self.theme.is_dark() else "moon", size=18, color=c["text_primary"]))
            self.search_btn.configure(image=IconFactory.image("search", size=16, color="#FFFFFF"))
            self.refresh_btn.configure(image=IconFactory.image("rotate", size=16, color=c["text_primary"]))
        except Exception:
            pass
    
    def _build_flight_status_card(self, parent):
        """Constrói o card principal de status de voo"""
        self.status_card = ctk.CTkFrame(
            parent,
            fg_color=COLORS["bg_card"],
            corner_radius=12,
            border_width=1,
            border_color=COLORS["border"]
        )
        self.status_card.pack(fill="x", pady=(0, 10))
        
        # Estado de loading
        self.loading_label = ctk.CTkLabel(
            self.status_card,
            text="Digite um código ICAO para começar",
            font=("Segoe UI", 14),
            text_color=COLORS["text_secondary"]
        )
        self.loading_label.pack(pady=40)
        
        # Conteúdo (oculto inicialmente)
        self.status_content = ctk.CTkFrame(self.status_card, fg_color="transparent")
        
        # Layout do card
        top_row = ctk.CTkFrame(self.status_content, fg_color="transparent")
        top_row.pack(fill="x", padx=20, pady=15)
        
        # Badge de categoria
        self.category_badge_container = ctk.CTkFrame(top_row, fg_color="transparent", width=150, height=50)
        self.category_badge_container.pack_propagate(False)
        self.category_badge_container.pack(side="left", padx=(0, 20))
        
        self.category_badge = None
        
        # Nome do aeroporto
        self.airport_name_label = ctk.CTkLabel(
            top_row,
            text="",
            font=("Segoe UI", 16, "bold"),
            text_color=COLORS["text_primary"]
        )
        self.airport_name_label.pack(side="left", padx=(0, 20))
        
        # Horário da observação
        self.observation_time_label = ctk.CTkLabel(
            top_row,
            text="",
            font=("Segoe UI", 11),
            text_color=COLORS["text_secondary"]
        )
        self.observation_time_label.pack(side="left", padx=(0, 20))
        
        # Descrição da categoria
        self.category_desc_label = ctk.CTkLabel(
            top_row,
            text="",
            font=("Segoe UI", 11, "italic"),
            text_color=COLORS["text_secondary"]
        )
        self.category_desc_label.pack(side="right")
        
        # Linha de detalhes
        details_row = ctk.CTkFrame(self.status_content, fg_color="transparent")
        details_row.pack(fill="x", padx=20, pady=(0, 15))
        
        # Temperatura
        self.temp_label = ctk.CTkLabel(
            details_row,
            text="",
            font=("Segoe UI", 14),
            text_color=COLORS["text_primary"]
        )
        self.temp_label.pack(side="left", padx=(0, 20))
        
        # Visibilidade
        self.visibility_label = ctk.CTkLabel(
            details_row,
            text="",
            font=("Segoe UI", 14),
            text_color=COLORS["text_primary"]
        )
        self.visibility_label.pack(side="left", padx=(0, 20))
        
        # Céu
        self.sky_label = ctk.CTkLabel(
            details_row,
            text="",
            font=("Segoe UI", 14),
            text_color=COLORS["text_primary"]
        )
        self.sky_label.pack(side="left")
    
    def _metric_title(self, parent, icon_name, text):
        """Cria um título de card com ícone Font Awesome."""
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(anchor="w", pady=(0, 10))
        ctk.CTkLabel(
            row,
            text="",
            image=IconFactory.image(icon_name, size=16, color=COLORS["accent_tertiary"]),
            fg_color="transparent"
        ).pack(side="left", padx=(0, 6))
        ctk.CTkLabel(
            row,
            text=text,
            font=("Segoe UI", 12, "bold"),
            text_color=COLORS["accent_tertiary"]
        ).pack(side="left")

    def _build_metrics_grid(self, parent):
        """Constrói a grid de cartões de métricas"""
        self.metrics_frame = ctk.CTkFrame(parent, fg_color="transparent")
        self.metrics_frame.pack(fill="both", pady=(0, 10))
        
        # Grid 3x2
        self.metrics_grid = ctk.CTkFrame(self.metrics_frame, fg_color="transparent")
        self.metrics_grid.pack(fill="both", expand=True)
        
        # Cartões individuais
        card_style = {
            "fg_color": COLORS["bg_card"],
            "corner_radius": 12,
            "border_width": 1,
            "border_color": COLORS["border"]
        }
        
        # Card 1: Vento
        self.wind_card = ctk.CTkFrame(self.metrics_grid, **card_style)
        self.wind_card.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")
        self.wind_card.grid_propagate(False)
        self.wind_card.configure(width=220, height=200)
        self.wind_content = ctk.CTkFrame(self.wind_card, fg_color="transparent")
        self.wind_content.pack(fill="both", expand=True, padx=15, pady=15)
        self._metric_title(self.wind_content, "wind", "Vento")
        self.wind_info_label = ctk.CTkLabel(
            self.wind_content,
            text="N/D",
            font=("Segoe UI", 14),
            text_color=COLORS["text_secondary"]
        )
        self.wind_info_label.pack(anchor="w")
        # Container dedicado à bússola (evita destruir labels ao atualizar)
        self.wind_compass_container = ctk.CTkFrame(self.wind_content, fg_color="transparent")
        self.wind_compass_container.pack(anchor="w", pady=(10, 0), fill="x", expand=True)
        
        # Card 2: Visibilidade
        self.visibility_card = ctk.CTkFrame(self.metrics_grid, **card_style)
        self.visibility_card.grid(row=0, column=1, padx=10, pady=10, sticky="nsew")
        self.visibility_card.grid_propagate(False)
        self.visibility_card.configure(width=220, height=200)
        self.visibility_content = ctk.CTkFrame(self.visibility_card, fg_color="transparent")
        self.visibility_content.pack(fill="both", expand=True, padx=15, pady=15)
        self._metric_title(self.visibility_content, "eye", "Visibilidade")
        self.visibility_info_label = ctk.CTkLabel(
            self.visibility_content,
            text="N/D",
            font=("Segoe UI", 14),
            text_color=COLORS["text_secondary"]
        )
        self.visibility_info_label.pack(anchor="w")
        
        # Card 3: Teto e Nuvens
        self.clouds_card = ctk.CTkFrame(self.metrics_grid, **card_style)
        self.clouds_card.grid(row=0, column=2, padx=10, pady=10, sticky="nsew")
        self.clouds_card.grid_propagate(False)
        self.clouds_card.configure(width=220, height=200)
        self.clouds_content = ctk.CTkFrame(self.clouds_card, fg_color="transparent")
        self.clouds_content.pack(fill="both", expand=True, padx=15, pady=15)
        self._metric_title(self.clouds_content, "cloud", "Teto e Nuvens")
        self.clouds_info_label = ctk.CTkLabel(
            self.clouds_content,
            text="N/D",
            font=("Segoe UI", 12),
            text_color=COLORS["text_secondary"],
            justify="left"
        )
        self.clouds_info_label.pack(anchor="w")
        
        # Card 4: Temperatura
        self.temp_card = ctk.CTkFrame(self.metrics_grid, **card_style)
        self.temp_card.grid(row=1, column=0, padx=10, pady=10, sticky="nsew")
        self.temp_card.grid_propagate(False)
        self.temp_card.configure(width=220, height=200)
        self.temp_content = ctk.CTkFrame(self.temp_card, fg_color="transparent")
        self.temp_content.pack(fill="both", expand=True, padx=15, pady=15)
        self._metric_title(self.temp_content, "temperature", "Temperatura")
        self.temp_info_label = ctk.CTkLabel(
            self.temp_content,
            text="N/D",
            font=("Segoe UI", 16, "bold"),
            text_color=COLORS["text_primary"]
        )
        self.temp_info_label.pack(anchor="w")
        
        # Card 5: Altimetro
        self.altimeter_card = ctk.CTkFrame(self.metrics_grid, **card_style)
        self.altimeter_card.grid(row=1, column=1, padx=10, pady=10, sticky="nsew")
        self.altimeter_card.grid_propagate(False)
        self.altimeter_card.configure(width=220, height=200)
        self.altimeter_content = ctk.CTkFrame(self.altimeter_card, fg_color="transparent")
        self.altimeter_content.pack(fill="both", expand=True, padx=15, pady=15)
        self._metric_title(self.altimeter_content, "gauge", "Altimetro (QNH)")
        self.altimeter_info_label = ctk.CTkLabel(
            self.altimeter_content,
            text="N/D",
            font=("Segoe UI", 14),
            text_color=COLORS["text_primary"]
        )
        self.altimeter_info_label.pack(anchor="w")
        
        # Card 6: Condições Meteorológicas
        self.weather_card = ctk.CTkFrame(self.metrics_grid, **card_style)
        self.weather_card.grid(row=1, column=2, padx=10, pady=10, sticky="nsew")
        self.weather_card.grid_propagate(False)
        self.weather_card.configure(width=220, height=200)
        self.weather_content = ctk.CTkFrame(self.weather_card, fg_color="transparent")
        self.weather_content.pack(fill="both", expand=True, padx=15, pady=15)
        self._metric_title(self.weather_content, "bolt", "Condições")
        self.weather_info_label = ctk.CTkLabel(
            self.weather_content,
            text="N/D",
            font=("Segoe UI", 12),
            text_color=COLORS["text_secondary"]
        )
        self.weather_info_label.pack(anchor="w")
        
        # Configura grid expansion
        for i in range(3):
            self.metrics_grid.grid_columnconfigure(i, weight=1)
        for i in range(2):
            self.metrics_grid.grid_rowconfigure(i, weight=1)
    
    def _build_notam_section(self, parent):
        """Constrói a seção de NOTAMs"""
        self.notam_frame = ctk.CTkFrame(
            parent,
            fg_color=COLORS["bg_card"],
            corner_radius=12,
            border_width=1,
            border_color=COLORS["border"]
        )
        self.notam_frame.pack(fill="x", pady=(0, 10))
        
        notam_content = ctk.CTkFrame(self.notam_frame, fg_color="transparent")
        notam_content.pack(fill="x", padx=20, pady=15)
        
        # Título da seção
        header_row = ctk.CTkFrame(notam_content, fg_color="transparent")
        header_row.pack(fill="x", pady=(0, 10))
        
        # Ícone + título NOTAM
        ctk.CTkLabel(
            header_row,
            text="",
            image=IconFactory.image("circle-info", size=18, color=COLORS["accent_secondary"]),
            fg_color="transparent"
        ).pack(side="left", padx=(0, 6))
        ctk.CTkLabel(
            header_row,
            text="NOTAMs (W.I.P)",
            font=("Segoe UI", 14, "bold"),
            text_color=COLORS["accent_secondary"]
        ).pack(side="left")
        
        # Botão de refresh de NOTAMs
        self.refresh_notam_btn = ctk.CTkButton(
            header_row,
            text="↻ Atualizar NOTAMs",
            font=("Segoe UI", 10),
            height=28,
            width=120,
            fg_color=COLORS["bg_element"],
            hover_color=COLORS["accent_primary"],
            border_width=1,
            border_color=COLORS["border"],
            command=self._refresh_notams
        )
        self.refresh_notam_btn.pack(side="right")
        
        # Estado de carregamento NOTAMs
        self.notam_loading_label = ctk.CTkLabel(
            notam_content,
            text="Clique em 'Atualizar NOTAMs' para carregar NOTAMs do aeroporto",
            font=("Segoe UI", 11),
            text_color=COLORS["text_secondary"]
        )
        self.notam_loading_label.pack(anchor="w", pady=(0, 10))
        
        # Container de NOTAMs
        self.notam_list_container = ctk.CTkFrame(notam_content, fg_color="transparent")
        self.notam_list_container.pack(fill="x", anchor="w")
        
        # Frame para a lista de NOTAMs scrollável
        self.notam_scroll = ctk.CTkScrollableFrame(
            self.notam_list_container,
            height=200,
            fg_color=COLORS["bg_element"],
            corner_radius=8,
            scrollbar_button_color=COLORS["accent_primary"],
            scrollbar_button_hover_color=COLORS["accent_secondary"]
        )
        self.notam_scroll.pack_propagate(False)
        
        # Estado vazio
        self.notam_empty_label = ctk.CTkLabel(
            self.notam_scroll,
            text="Nenhuma NOTAM disponível",
            font=("Segoe UI", 11),
            text_color=COLORS["text_secondary"]
        )
        self.notam_empty_label.pack(pady=10)
    

    def _build_taf_section(self, parent):
        """Constrói a seção de TAF (Terminal Aerodrome Forecast)"""
        self.taf_frame = ctk.CTkFrame(
            parent,
            fg_color=COLORS["bg_card"],
            corner_radius=12,
            border_width=1,
            border_color=COLORS["border"]
        )
        self.taf_frame.pack(fill="x", pady=(0, 10))

        taf_content = ctk.CTkFrame(self.taf_frame, fg_color="transparent")
        taf_content.pack(fill="x", padx=20, pady=15)

        # Título da seção
        header_row = ctk.CTkFrame(taf_content, fg_color="transparent")
        header_row.pack(fill="x", pady=(0, 10))

        # Ícone + título TAF
        ctk.CTkLabel(
            header_row,
            text="",
            image=IconFactory.image("cloud-sun", size=18, color=COLORS["accent_tertiary"]),
            fg_color="transparent"
        ).pack(side="left", padx=(0, 6))
        ctk.CTkLabel(
            header_row,
            text="TAF (Previsão Terminal)",
            font=("Segoe UI", 14, "bold"),
            text_color=COLORS["accent_tertiary"]
        ).pack(side="left")

        # Botão de refresh de TAF
        self.refresh_taf_btn = ctk.CTkButton(
            header_row,
            text="↻ Atualizar TAF",
            font=("Segoe UI", 10),
            height=28,
            width=120,
            fg_color=COLORS["bg_element"],
            hover_color=COLORS["accent_primary"],
            border_width=1,
            border_color=COLORS["border"],
            command=self._refresh_taf
        )
        self.refresh_taf_btn.pack(side="right")

        # Label de status/carregamento
        self.taf_loading_label = ctk.CTkLabel(
            taf_content,
            text="Pesquise um aeroporto para ver o TAF",
            font=("Segoe UI", 11),
            text_color=COLORS["text_secondary"]
        )
        self.taf_loading_label.pack(anchor="w", pady=(0, 5))

        # TAF bruto (texto monoespaçado)
        self.taf_raw_label = ctk.CTkLabel(
            taf_content,
            text="",
            font=("Courier New", 11),
            text_color=COLORS["text_primary"],
            justify="left",
            wraplength=700
        )
        self.taf_raw_label.pack(anchor="w", pady=(0, 5))

        # Container de períodos decodificados (estilo METAR)
        self.taf_periods_container = ctk.CTkFrame(
            taf_content,
            fg_color=COLORS["bg_element"],
            corner_radius=10
        )
        self.taf_periods_container.pack(anchor="w", fill="x", pady=(5, 0), padx=(0, 5))

        # Label informativa dentro do container
        self.taf_periods_label = ctk.CTkLabel(
            self.taf_periods_container,
            text="",
            font=("Segoe UI", 10),
            text_color=COLORS["text_secondary"],
            justify="left",
            wraplength=680
        )
        self.taf_periods_label.pack(anchor="w", padx=12, pady=10)

    def _refresh_taf(self):
        """Atualiza o TAF do aeroporto atual"""
        if self.current_data:
            icao = self.icao_entry.get().strip()
            if not icao and self.history.get_history():
                icao = self.history.get_history()[0]
            if icao:
                self._fetch_taf(icao)

    def _fetch_taf(self, icao):
        """Busca TAF para o código ICAO e atualiza a interface"""
        self.refresh_taf_btn.configure(state="disabled")
        self.taf_loading_label.configure(text=f"Buscando TAF para {icao}...")
        self.taf_raw_label.configure(text="")
        self.taf_periods_label.configure(text="")

        def fetch_taf_data():
            taf, error = self.taf_client.get_taf(icao)

            def on_complete():
                self.refresh_taf_btn.configure(state="normal")
                if error:
                    self.taf_loading_label.configure(text=error)
                    return
                self.taf_loading_label.configure(text=f"TAF de {icao} (válido até {taf.get('end_time', {}).get('repr', 'N/D')})")
                self.taf_raw_label.configure(text=taf.get("raw", ""))
                # Resumo decodificado dos períodos de forecast (estilo METAR)
                periods = taf.get("forecast", [])
                if periods:
                    lines_txt = []
                    for p in periods[:6]:
                        d = TAFDecoder.decode_period(p)
                        if not d:
                            continue
                        header = f"[{d['type']} {d['start']}→{d['end']}]"
                        if d["rules"]:
                            header += f"  {d['rules']}"
                        lines_txt.append(f"• {header}")
                        lines_txt.append(f"   Vento: {d['wind_text']}   Vis: {d['vis_text']}")
                        lines_txt.append(f"   Nuvens: {d['clouds_text']}")
                    self.taf_periods_label.configure(text="\n".join(lines_txt))
                else:
                    self.taf_periods_label.configure(text="Sem períodos de forecast detalhados.")

            self.after(0, on_complete)

        threading.Thread(target=fetch_taf_data, daemon=True).start()

    def _build_footer(self, parent):
        """Constrói o rodapé com METAR bruto"""
        self.footer_frame = ctk.CTkFrame(
            parent,
            fg_color=COLORS["bg_card"],
            corner_radius=12,
            border_width=1,
            border_color=COLORS["border"]
        )
        self.footer_frame.pack(fill="x", pady=(0, 10))
        
        footer_content = ctk.CTkFrame(self.footer_frame, fg_color="transparent")
        footer_content.pack(fill="x", padx=20, pady=15)
        
        # Label METAR bruto com ícone
        _mf = ctk.CTkFrame(footer_content, fg_color="transparent")
        _mf.pack(anchor="w", pady=(0, 5))
        ctk.CTkLabel(
            _mf,
            text="",
            image=IconFactory.image("copy", size=14, color=COLORS["text_secondary"]),
            fg_color="transparent"
        ).pack(side="left", padx=(0, 6))
        ctk.CTkLabel(
            _mf,
            text="METAR Bruto:",
            font=("Segoe UI", 11, "bold"),
            text_color=COLORS["text_secondary"]
        ).pack(side="left")
        
        self.raw_metar_label = ctk.CTkLabel(
            footer_content,
            text="Nenhum dado disponível",
            font=("Courier New", 12),
            text_color=COLORS["text_secondary"],
            justify="left"
        )
        self.raw_metar_label.pack(anchor="w", pady=(0, 10))
        
        # Botão de cópia
        self.copy_btn = ctk.CTkButton(
            footer_content,
            text=" Copiar",
            image=IconFactory.image("copy", size=15, color="#FFFFFF"),
            font=("Segoe UI", 10),
            height=30,
            width=100,
            fg_color=COLORS["bg_element"],
            hover_color=COLORS["accent_primary"],
            border_width=1,
            border_color=COLORS["border"],
            command=self._copy_raw_metar
        )
        self.copy_btn.pack(anchor="e")
    
    def _update_history_chips(self):
        """Atualiza os chips de histórico de buscas"""
        # Limpa chips existentes
        for widget in self.history_frame.winfo_children():
            widget.destroy()
        
        # Cria novos chips
        for icao in self.history.get_history()[:5]:
            chip = ctk.CTkButton(
                self.history_frame,
                text=icao,
                font=("Segoe UI", 10),
                height=25,
                width=60,
                fg_color=COLORS["bg_element"],
                hover_color=COLORS["accent_primary"],
                border_width=1,
                border_color=COLORS["border"],
                command=lambda code=icao: self._search_icao(code)
            )
            chip.pack(side="left", padx=(0, 5))
    
    def _show_loading(self):
        """Mostra estado de carregamento"""
        # Clean up any leftover widgets from previous searches
        self._cleanup_status_widgets()
        
        self.loading_label.pack(pady=40)
        self.status_content.pack_forget()
        
        # Desabilita botões
        self.search_btn.configure(state="disabled")
        self.refresh_btn.configure(state="disabled")
    
    def _hide_loading(self):
        """Esconde estado de carregamento"""
        self.loading_label.pack_forget()
        self.status_content.pack(fill="x")
        
        # Habilita botões
        self.search_btn.configure(state="normal")
        self.refresh_btn.configure(state="normal")
    
    def _cleanup_status_widgets(self):
        """Remove widgets leftovers from previous searches to prevent UI conflicts"""
        # Remove retry labels from status_card (but not from status_content or loading_label)
        for widget in self.status_card.winfo_children():
            if widget != self.status_content and widget != self.loading_label:
                widget.pack_forget()
    
    def _on_search(self, event=None):
        """Manipulador de busca"""
        icao = self.icao_entry.get().strip().upper()
        if icao:
            self._search_icao(icao)
    
    def _search_icao(self, icao):
        """Busca METAR para um código ICAO"""
        self._show_loading()
        self.loading_label.configure(text=f"Buscando dados para {icao}...")
        
        # Atualiza histórico (em bloco protegido para não travar a busca)
        try:
            self.history.add(icao)
            self._update_history_chips()
        except Exception:
            pass
        
        # Thread para requisição API
        def fetch_data():
            data, error = self.api_client.get_metar(icao)
            
            def on_complete():
                try:
                    if error:
                        self.loading_label.configure(text=error)
                        retry_label = ctk.CTkLabel(
                            self.status_card,
                            text="Verifique o código ICAO e tente novamente.",
                            font=("Segoe UI", 12),
                            text_color=COLORS["text_secondary"]
                        )
                        retry_label.pack(pady=10)
                        self._hide_loading()
                        # Remove o label de retry depois de 5 segundos
                        self.after(5000, lambda: retry_label.pack_forget() if retry_label.winfo_exists() else None)
                    else:
                        self.current_data = data
                        # Reexibe o conteúdo ANTES de atualizar (evita estado de loading travado)
                        self._hide_loading()
                        self._update_ui(data)
                        # Automatically fetch NOTAMs and TAF after METAR is loaded
                        self._fetch_notams(icao)
                        self._fetch_taf(icao)
                except Exception as e:
                    # Em caso de falha inesperada, garante que a UI volta ao estado normal
                    print(f"[WARN] Erro em on_complete: {e}")
                    try:
                        self._hide_loading()
                    except Exception:
                        pass
            
            self.after(0, on_complete)
        
        threading.Thread(target=fetch_data, daemon=True).start()
    
    def _on_refresh(self):
        """Atualiza os dados do aeroporto atual"""
        if self.current_data:
            icao = self.icao_entry.get().strip()
            if not icao and self.history.get_history():
                icao = self.history.get_history()[0]
            if icao:
                self._search_icao(icao)
                # The NOTAMs will be automatically fetched in _search_icao's on_complete callback
    
    def _refresh_notams(self):
        """Atualiza os NOTAMs do aeroporto atual"""
        if self.current_data:
            icao = self.icao_entry.get().strip()
            if not icao and self.history.get_history():
                icao = self.history.get_history()[0]
            if icao:
                self._fetch_notams(icao)
    
    def _fetch_notams(self, icao):
        """Busca NOTAMs para o código ICAO e atualiza a interface"""
        # Mostra estado de carregamento
        self.refresh_notam_btn.configure(state="disabled")
        self.notam_loading_label.configure(text=f"Buscando NOTAMs para {icao}...")
        self.notam_empty_label.pack_forget()
        
        # Thread para requisição NOTAM
        def fetch_notam_data():
            notams, error = self.notam_client.get_notams(icao)
            
            def on_complete():
                self.refresh_notam_btn.configure(state="normal")
                if error:
                    if notams is None or len(notams) == 0:
                        self.notam_loading_label.configure(text=error)
                        self.notam_empty_label.configure(text="Nenhuma NOTAM disponível")
                        self.notam_empty_label.pack(pady=10)
                else:
                    self.current_notams = notams
                    self._update_notam_ui(notams)
            
            self.after(0, on_complete)
        
        threading.Thread(target=fetch_notam_data, daemon=True).start()
    
    def _update_notam_ui(self, notams):
        """Atualiza a interface com os NOTAMs recebidos"""
        # Limpa o container
        for widget in self.notam_scroll.winfo_children():
            widget.destroy()
        
        if not notams or len(notams) == 0:
            self.notam_loading_label.configure(text="Nenhuma NOTAM disponível para este aeroporto.")
            self.notam_empty_label = ctk.CTkLabel(
                self.notam_scroll,
                text="Nenhuma NOTAM disponível",
                font=("Segoe UI", 11),
                text_color=COLORS["text_secondary"]
            )
            self.notam_empty_label.pack(pady=10)
            return
        
        self.notam_loading_label.configure(text=f"Total: {len(notams)} NOTAM(s) encontrada(s)")
        
        for notam in notams:
            notam_card = ctk.CTkFrame(
                self.notam_scroll,
                fg_color=COLORS["bg_element"],
                corner_radius=8,
                border_width=1,
                border_color=COLORS["border"]
            )
            notam_card.pack(fill="x", pady=(0, 5))
            
            # Número da NOTAM
            notam_num = notam.get("decoded", {}).get("number", "N/D")
            notam_type = notam.get("decoded", {}).get("type", "N/A")
            
            ctk.CTkLabel(
                notam_card,
                text=f"#{notam_num} - {notam_type}",
                font=("Segoe UI", 10, "bold"),
                text_color=COLORS["accent_tertiary"]
            ).pack(anchor="w", padx=10, pady=(8, 2))
            
            # Conteúdo da NOTAM (raw)
            raw_text = notam.get("raw", "Nenhum conteúdo disponível")
            ctk.CTkLabel(
                notam_card,
                text=raw_text,
                font=("Courier New", 9),
                text_color=COLORS["text_primary"],
                justify="left",
                wraplength=550
            ).pack(anchor="w", padx=10, pady=(0, 8))

    def _copy_raw_metar(self):
        """Copia o METAR bruto para a área de transferência"""
        raw_text = METARDecoder.get_raw_metar(self.current_data) if self.current_data else ""
        if raw_text:
            self.clipboard_clear()
            self.clipboard_append(raw_text)
            self.copy_btn.configure(text="✓ Copiado!")
            self.after(2000, lambda: self.copy_btn.configure(text="📋 Copiar"))
    
    def _update_ui(self, data):
        """Atualiza a interface com os dados METAR"""
        try:
            # Informações do aeroporto
            airport_info = METARDecoder.extract_airport_info(data)
            if airport_info:
                self.airport_name_label.configure(
                    text=f"{airport_info['icao']} - {airport_info['name']}"
                )
                
                # Formatação do horário
                obs_time = airport_info.get('utc_time', '')
                if obs_time:
                    self.observation_time_label.configure(text=f"Obs: {obs_time}")
            
            # Categoria de voo
            category = METARDecoder.extract_flight_category(data)
            if category:
                # Remove badge anterior
                if self.category_badge:
                    self.category_badge.destroy()
                    self.category_badge = None
                
                self.category_badge = FlightCategoryBadge(self.category_badge_container, category)
                self.category_badge.pack(fill="both", expand=True)
                self.category_desc_label.configure(
                    text=FlightCategoryBadge.CATEGORY_DESCRIPTIONS.get(category, "")
                )
            
            # Vento
            wind_data = METARDecoder.extract_wind(data)
            if wind_data:
                wind_text = f"{wind_data['speed']} nós ({wind_data['direction_text']})"
                self.wind_info_label.configure(text=wind_text)
                
                # Atualiza bússola do vento - limpa apenas o container dedicado
                for widget in list(self.wind_compass_container.winfo_children()):
                    widget.destroy()
                
                compass = WindCompass(
                    self.wind_compass_container, 
                    direction=wind_data['direction'],
                    speed=wind_data['speed'],
                    gust=wind_data['gust']
                )
                compass.pack(anchor="w", pady=(10, 0))
            else:
                self.wind_info_label.configure(text="N/D")
                for widget in list(self.wind_compass_container.winfo_children()):
                    widget.destroy()
            
            # Visibilidade
            vis_data = METARDecoder.extract_visibility(data)
            if vis_data:
                vis_text = f"{vis_data['distance']} {vis_data['unit']}"
                self.visibility_info_label.configure(text=vis_text)
                self.visibility_label.configure(text=f"Vis: {vis_data['text']}")
            else:
                self.visibility_info_label.configure(text="N/D")
            
            # Nuvens
            clouds_data = METARDecoder.extract_clouds(data)
            if clouds_data:
                clouds_text = "\n".join([f"{c['type']} {c['altitude_text']}" for c in clouds_data[:3]])
                self.clouds_info_label.configure(text=clouds_text)
                self.sky_label.configure(
                    text=f"☁️ {clouds_data[0]['type']} {clouds_data[0]['altitude']}ft"
                )
            else:
                self.clouds_info_label.configure(text="N/D")
            
            # Temperatura
            temp_data = METARDecoder.extract_temperature(data)
            if temp_data:
                self.temp_info_label.configure(
                    text=f"{temp_data['temperature']}°C"
                )
                self.temp_label.configure(
                    text=f"🌡️ {temp_data['temperature']}°C"
                )
            else:
                self.temp_info_label.configure(text="N/D")
            
            # Altimetro
            alt_data = METARDecoder.extract_altimeter(data)
            if alt_data:
                alt_text = f"{alt_data['pressure_hpa']} hPa\n({alt_data['pressure_inhg']} inHg)"
                self.altimeter_info_label.configure(text=alt_text)
            else:
                self.altimeter_info_label.configure(text="N/D")
            
            # Condições meteorológicas
            weather_data = METARDecoder.extract_weather_conditions(data)
            if weather_data:
                weather_text = "\n".join([w['description'] for w in weather_data[:4]])
                self.weather_info_label.configure(text=weather_text)
            else:
                self.weather_info_label.configure(text="Sem condições adversas")
            
            # METAR bruto
            raw_text = METARDecoder.get_raw_metar(data)
            if raw_text:
                self.raw_metar_label.configure(text=raw_text)
        except Exception as e:
            # Falha na atualização de um widget não deve travar a UI nem
            # impedir buscas futuras. Apenas registra o erro.
            print(f"[WARN] Erro ao atualizar UI: {e}")


class App(ctk.CTk):
    """Aplicação principal do Guayanaz Weather PRO"""
    
    def __init__(self):
        super().__init__()
        
        # Configurações da janela
        self.title("Guayanaz Weather PRO")
        self.geometry("900x800")
        self.minsize(900, 700)
        self.configure(fg_color=COLORS["bg_dark"])
        
        # Ícone da janela
        try:
            icon_path = os.path.join(os.path.dirname(__file__), "icon.ico")
            if os.path.exists(icon_path):
                self.iconbitmap(icon_path)
        except:
            pass
        
        # Inicializa componentes
        self.api_client = METARClient(API_KEY)
        self.notam_client = NOTAMClient(NOTAM_API_KEY)
        self.taf_client = TAFClient(NOTAM_API_KEY)
        self.theme = ThemeManager()
        self.history = SearchHistory()
        
        # Inicializa dashboard
        self.dashboard = WeatherDashboard(self, self.api_client, self.notam_client, self.taf_client, self.history, self.theme)
        self.dashboard.pack(fill="both", expand=True)
        
        # Centraliza a janela
        self.center_window()
    
    def center_window(self):
        """Centraliza a janela na tela"""
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f"+{x}+{y}")


if __name__ == "__main__":
    app = App()
    app.mainloop()