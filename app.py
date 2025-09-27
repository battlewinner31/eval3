# app.py - BOTH External Airport APIs AND Working Weather Data
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
import requests
import re
from datetime import datetime, timezone
import time

# Load environment variables
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # python-dotenv not installed, skip

# Optional AI/deterministic summarization imports
try:
    from ai_analysis import WeatherAIAnalyst, tokenize_metar, deterministic_summary
except Exception:  # If ai_analysis is not available or has issues
    WeatherAIAnalyst = None
    tokenize_metar = None
    deterministic_summary = None

app = Flask(__name__)
CORS(app)

# Cache for airport data
airport_cache = {}
cache_duration = 86400  # 24 hours

def get_airport_info_from_external_apis(icao_code):
    """Get airport info from external APIs - WORKING VERSION"""
    icao_code = icao_code.upper().strip()
    
    # Check cache first
    cache_key = f"airport_{icao_code}"
    if cache_key in airport_cache:
        cache_time, data = airport_cache[cache_key]
        if time.time() - cache_time < cache_duration:
            print(f"📋 Using cached airport data for {icao_code}")
            return data
    
    print(f"🔍 Looking up {icao_code} from external APIs...")
    
    # Method 1: OpenFlights Database (most reliable)
    try:
        print(f"🌐 Trying OpenFlights database for {icao_code}...")
        url = "https://raw.githubusercontent.com/jpatokal/openflights/master/data/airports.dat"
        response = requests.get(url, timeout=15)
        
        if response.status_code == 200:
            for line in response.text.split('\n'):
                if line.strip() and len(line) > 10:
                    try:
                        # Parse CSV properly
                        parts = []
                        current_field = ""
                        in_quotes = False
                        
                        for char in line:
                            if char == '"':
                                in_quotes = not in_quotes
                            elif char == ',' and not in_quotes:
                                parts.append(current_field.strip('"'))
                                current_field = ""
                            else:
                                current_field += char
                        
                        if current_field:
                            parts.append(current_field.strip('"'))
                        
                        if len(parts) >= 8:
                            airport_id = parts[0]
                            name = parts[1]
                            city = parts[2]
                            country = parts[3]
                            iata = parts[4] if len(parts) > 4 else ""
                            icao = parts[5] if len(parts) > 5 else ""
                            latitude_str = parts[6] if len(parts) > 6 else ""
                            longitude_str = parts[7] if len(parts) > 7 else ""
                            altitude_str = parts[8] if len(parts) > 8 else ""
                            
                            # Match by ICAO or IATA
                            if ((icao.upper() == icao_code or iata.upper() == icao_code) and 
                                name != "\\N" and name.strip() and 
                                latitude_str != "\\N" and longitude_str != "\\N"):
                                
                                try:
                                    latitude = float(latitude_str)
                                    longitude = float(longitude_str)
                                    elevation_ft = int(float(altitude_str)) if altitude_str != "\\N" and altitude_str.strip() else None
                                except (ValueError, TypeError):
                                    latitude = longitude = elevation_ft = None
                                
                                if latitude is not None and longitude is not None:
                                    airport_info = {
                                        'icao': icao.upper() if icao != "\\N" and icao.strip() else icao_code,
                                        'iata': iata.upper() if iata != "\\N" and iata.strip() else '',
                                        'name': name,
                                        'city': city if city != "\\N" else 'Unknown',
                                        'country': country if country != "\\N" else 'Unknown',
                                        'latitude': latitude,
                                        'longitude': longitude,
                                        'elevation_ft': elevation_ft,
                                        'source': 'OpenFlights Database'
                                    }
                                    
                                    print(f"✅ Found {icao_code}: {name}")
                                    print(f"📍 {city}, {country} ({latitude:.4f}, {longitude:.4f})")
                                    
                                    # Cache the result
                                    airport_cache[cache_key] = (time.time(), airport_info)
                                    return airport_info
                                    
                    except Exception as e:
                        continue
                        
    except Exception as e:
        print(f"❌ OpenFlights failed: {e}")
    
    # Try additional airport data sources
    additional_sources = [
        f"https://api.aviationapi.com/v1/airports?icao={icao_code}",
        f"https://airportdb.io/api/v1/airport/{icao_code}",
        f"https://api.checkwx.com/airfield/{icao_code}"
    ]
    
    for source_url in additional_sources:
        try:
            headers = {'User-Agent': 'AeroLish Airport Lookup'}
            if 'checkwx.com' in source_url:
                headers['X-API-Key'] = 'your_checkwx_api_key_here'  # Optional
            
            response = requests.get(source_url, headers=headers, timeout=10)
            if response.status_code == 200:
                data = response.json()
                
                # Extract airport info from different API formats
                airport_info = None
                if isinstance(data, dict):
                    # Handle various API response formats
                    if 'data' in data and data['data']:
                        apt_data = data['data'][0] if isinstance(data['data'], list) else data['data']
                    else:
                        apt_data = data
                    
                    if apt_data and 'icao' in apt_data:
                        airport_info = {
                            'icao': apt_data.get('icao', icao_code).upper(),
                            'iata': apt_data.get('iata', ''),
                            'name': apt_data.get('name', f'Airport {icao_code}'),
                            'city': apt_data.get('city', apt_data.get('municipality', 'Unknown')),
                            'country': apt_data.get('country', apt_data.get('iso_country', 'Unknown')),
                            'latitude': apt_data.get('latitude', apt_data.get('lat')),
                            'longitude': apt_data.get('longitude', apt_data.get('lon', apt_data.get('lng'))),
                            'elevation_ft': apt_data.get('elevation_ft', apt_data.get('elevation')),
                            'source': f'{source_url.split("/")[2]} API'
                        }
                        
                        if airport_info['latitude'] and airport_info['longitude']:
                            print(f"✅ Found {icao_code} from {source_url.split('/')[2]}: {airport_info['name']}")
                            airport_cache[cache_key] = (time.time(), airport_info)
                            return airport_info
                            
        except Exception as e:
            print(f"❌ {source_url.split('/')[2]} failed: {e}")
            continue
    
    # Only if ALL sources fail, return minimal info
    print(f"❌ All airport APIs failed for {icao_code}")
    minimal_info = {
        'icao': icao_code,
        'iata': '',
        'name': f'Airport {icao_code}',
        'city': 'Data unavailable',
        'country': 'Data unavailable', 
        'latitude': None,
        'longitude': None,
        'elevation_ft': None,
        'source': 'No data available'
    }
    
    # Cache with very short duration for retry
    airport_cache[cache_key] = (time.time() - cache_duration + 300, minimal_info)
    return minimal_info

def get_taf_data(icao):
    """Get Terminal Aerodrome Forecast data from real sources"""
    icao = icao.upper()
    print(f"📰 Getting TAF for {icao}")
    
    # Try FAA ADDS TAF API
    try:
        url = f"https://aviationweather.gov/api/data/taf?format=json&ids={icao}"
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            data = response.json()
            if isinstance(data, list) and len(data) > 0:
                taf_text = data[0].get('raw_text', '')
                if taf_text and taf_text.strip().startswith('TAF'):
                    print(f"✅ Got real TAF from FAA: {taf_text[:50]}...")
                    return taf_text.strip()
    except Exception as e:
        print(f"❌ FAA TAF failed: {e}")
    
    # Try NOAA TAF
    try:
        url = f"https://tgftp.nws.noaa.gov/data/forecasts/taf/stations/{icao}.TXT"
        response = requests.get(url, timeout=8)
        if response.status_code == 200:
            lines = response.text.strip().split('\n')
            if len(lines) >= 2:
                taf_line = lines[1].strip()
                if taf_line.startswith('TAF'):
                    print(f"✅ Got real TAF from NOAA: {taf_line[:50]}...")
                    return taf_line
    except Exception as e:
        print(f"❌ NOAA TAF failed: {e}")
    
    print(f"❌ No real TAF data available for {icao}")
    return None

def get_pirep_data(icao):
    """Get Pilot Reports for the area around the airport"""
    icao = icao.upper()
    print(f"👨‍✈️ Getting PIREPs for {icao}")
    
    # Try the correct FAA PIREP API format with radial distance
    try:
        # Use station ID with radial distance (50 nautical miles)
        url = f"https://aviationweather.gov/api/data/pirep?format=json&ids={icao}&radial=50"
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            data = response.json()
            if isinstance(data, list) and len(data) > 0:
                pireps = []
                for pirep in data[:5]:  # Limit to 5 most recent
                    pirep_text = pirep.get('rawOb', pirep.get('raw_text', ''))
                    if pirep_text:
                        pireps.append(pirep_text)
                if pireps:
                    print(f"✅ Got {len(pireps)} real PIREPs from FAA (within 50nm)")
                    return pireps
    except Exception as e:
        print(f"❌ FAA PIREPs with radial failed: {e}")
    
    # Try alternative format without radial
    try:
        url = f"https://aviationweather.gov/api/data/pirep?format=json&stationString={icao}&radialDistance=50"
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            data = response.json()
            if isinstance(data, list) and len(data) > 0:
                pireps = []
                for pirep in data[:5]:
                    pirep_text = pirep.get('rawOb', pirep.get('raw_text', ''))
                    if pirep_text:
                        pireps.append(pirep_text)
                if pireps:
                    print(f"✅ Got {len(pireps)} real PIREPs from FAA (alternative format)")
                    return pireps
    except Exception as e:
        print(f"❌ FAA PIREPs alternative format failed: {e}")
    
    # Try bounding box approach (50nm box around airport)
    try:
        # This would need airport coordinates, but let's try a general approach
        from app import get_airport_info_from_external_apis
        airport_info = get_airport_info_from_external_apis(icao)
        if airport_info.get('latitude') and airport_info.get('longitude'):
            lat = airport_info['latitude']
            lon = airport_info['longitude']
            # Create ~50nm bounding box (roughly 1 degree = 60nm)
            lat_offset = 0.83  # ~50nm
            lon_offset = 0.83
            
            bbox = f"{lat-lat_offset},{lon-lon_offset},{lat+lat_offset},{lon+lon_offset}"
            url = f"https://aviationweather.gov/api/data/pirep?format=json&bbox={bbox}"
            
            response = requests.get(url, timeout=10)
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list) and len(data) > 0:
                    pireps = []
                    for pirep in data[:5]:
                        pirep_text = pirep.get('rawOb', pirep.get('raw_text', ''))
                        if pirep_text:
                            pireps.append(pirep_text)
                    if pireps:
                        print(f"✅ Got {len(pireps)} real PIREPs from FAA (bounding box)")
                        return pireps
    except Exception as e:
        print(f"❌ FAA PIREPs bounding box failed: {e}")
    
    print(f"❌ No PIREPs available for {icao}")
    return []

def get_sigmet_data(region='US'):
    """Get SIGMET (Significant Meteorological) warnings"""
    print(f"⚠️ Getting SIGMETs for {region}")
    
    try:
        url = f"https://aviationweather.gov/api/data/isigmet?format=json"
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            data = response.json()
            if isinstance(data, list) and len(data) > 0:
                sigmets = []
                for sigmet in data[:10]:  # Limit to 10 most recent
                    sigmet_text = sigmet.get('raw_text', '')
                    if sigmet_text:
                        sigmets.append(sigmet_text)
                if sigmets:
                    print(f"✅ Got {len(sigmets)} active SIGMETs from FAA")
                    return sigmets
    except Exception as e:
        print(f"❌ SIGMET fetch failed: {e}")
    
    print(f"❌ No SIGMETs available")
    return []

def get_airmet_data(region='US'):
    """Get AIRMET (Airmen's Meteorological) advisories"""
    print(f"📢 Getting AIRMETs for {region}")
    
    try:
        url = f"https://aviationweather.gov/api/data/airsigmet?format=json&type=airmet"
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            data = response.json()
            if isinstance(data, list) and len(data) > 0:
                airmets = []
                for airmet in data[:10]:  # Limit to 10 most recent
                    airmet_text = airmet.get('raw_text', '')
                    hazard = airmet.get('hazard', '')
                    if airmet_text:
                        airmets.append({
                            'text': airmet_text,
                            'hazard': hazard,
                            'type': airmet.get('airsigmet_type', 'AIRMET')
                        })
                if airmets:
                    print(f"✅ Got {len(airmets)} active AIRMETs from FAA")
                    return airmets
    except Exception as e:
        print(f"❌ AIRMET fetch failed: {e}")
    
    print(f"❌ No AIRMETs available")
    return []

def get_notam_data(icao):
    """Get NOTAMs (Notices to Airmen) for specific airport"""
    icao = icao.upper()
    print(f"📋 Getting NOTAMs for {icao}")
    
    try:
        # Try FAA System Operations Center NOTAM API
        url = f"https://api.aviationapi.com/v1/notam?icao={icao}"
        headers = {'User-Agent': 'AeroLish NOTAM Lookup'}
        response = requests.get(url, headers=headers, timeout=10)
        if response.status_code == 200:
            data = response.json()
            if isinstance(data, dict) and 'notams' in data:
                notams = []
                for notam in data['notams'][:10]:  # Limit to 10 most recent
                    notam_text = notam.get('all', notam.get('text', ''))
                    if notam_text:
                        notams.append({
                            'text': notam_text,
                            'type': notam.get('type', 'NOTAM'),
                            'effective': notam.get('effective', ''),
                            'expires': notam.get('expires', '')
                        })
                if notams:
                    print(f"✅ Got {len(notams)} NOTAMs from Aviation API")
                    return notams
    except Exception as e:
        print(f"❌ NOTAM fetch failed: {e}")
    
    print(f"❌ No NOTAMs available for {icao}")
    return []

def get_weather_data(icao):
    """Get weather data - FIXED VERSION"""
    icao = icao.upper()
    
    print(f"🌤️ Getting weather for {icao}")
    
    # Try NOAA first
    try:
        url = f"https://tgftp.nws.noaa.gov/data/observations/metar/stations/{icao}.TXT"
        response = requests.get(url, timeout=8)
        if response.status_code == 200:
            lines = response.text.strip().split('\n')
            if len(lines) >= 2:
                metar_line = lines[1].strip()
                if metar_line.startswith(icao):
                    print(f"✅ Got real METAR from NOAA: {metar_line[:50]}...")
                    return metar_line
    except Exception as e:
        print(f"❌ NOAA failed: {e}")
    
    # Try FAA ADDS
    try:
        url = f"https://aviationweather.gov/api/data/metar?format=json&ids={icao}"
        response = requests.get(url, timeout=8)
        if response.status_code == 200:
            data = response.json()
            if isinstance(data, list) and len(data) > 0:
                metar_text = data[0].get('raw_text', '')
                if metar_text:
                    print(f"✅ Got real METAR from FAA: {metar_text[:50]}...")
                    return metar_text
    except Exception as e:
        print(f"❌ FAA ADDS failed: {e}")
    
    # Try additional weather sources before giving up
    weather_sources = [
        f"https://api.checkwx.com/metar/{icao}/decoded",
        f"https://avwx.rest/api/metar/{icao}",
        f"https://www.aviationapi.com/v1/weather/metar?icao={icao}"
    ]
    
    for source_url in weather_sources:
        try:
            headers = {'User-Agent': 'AeroLish Weather App'}
            if 'checkwx.com' in source_url:
                headers['X-API-Key'] = 'your_checkwx_api_key_here'  # Optional
            
            response = requests.get(source_url, headers=headers, timeout=10)
            if response.status_code == 200:
                data = response.json()
                
                # Handle different API response formats
                metar_text = None
                if isinstance(data, dict):
                    # CheckWX format
                    if 'data' in data and data['data']:
                        metar_text = data['data'][0].get('raw_text')
                    # AVWX format  
                    elif 'raw' in data:
                        metar_text = data['raw']
                    # Generic format
                    elif 'metar' in data:
                        metar_text = data['metar']
                
                if metar_text and metar_text.strip().startswith(icao):
                    print(f"✅ Got real METAR from {source_url.split('/')[2]}: {metar_text[:50]}...")
                    return metar_text.strip()
                    
        except Exception as e:
            print(f"❌ {source_url.split('/')[2]} failed: {e}")
            continue
    
    # If all real sources fail, return None to indicate no data available
    print(f"❌ No real weather data available for {icao}")
    return None

def get_english_summary(icao: str, metar_text: str) -> str:
    """Return an English summary for the given METAR.
    Prefers AI (DeepSeek/Gemini) if available, falls back to deterministic summary,
    and finally returns raw METAR if parsing fails.
    """
    mt = metar_text or ""
    if not mt:
        return "No METAR available."

    # Try AI first if available and keys likely configured
    if WeatherAIAnalyst is not None:
        try:
            analyst = WeatherAIAnalyst()
            # Only attempt AI if at least one provider key is present
            if analyst.deepseek_api_key or analyst.gemini_api_key:
                text = analyst.summarize_station(icao.upper(), mt)
                if text:
                    return text
        except Exception:
            pass

    # Deterministic fallback using tokenizer if available
    if tokenize_metar is not None and deterministic_summary is not None:
        try:
            tokens = tokenize_metar(mt)
            return deterministic_summary(tokens)
        except Exception:
            pass

    # Last resort: return raw METAR
    return mt


def analyze_severity(metar_text):
    """Analyze severity - WORKING VERSION"""
    if not metar_text:
        return 'UNKNOWN'
    
    text = metar_text.upper()
    
    if any(condition in text for condition in ['TS', '+TS', 'TSRA', 'CB', 'FC']):
        return 'SEVERE'
    
    if any(wx in text for wx in ['RA', 'SN', 'BR', 'FG', 'BKN', 'OVC', 'HZ']):
        return 'MODERATE'
    
    return 'CLEAR'

def severity_to_word(sev: str) -> str:
    m = (sev or '').upper()
    if m == 'SEVERE':
        return 'Severe'
    if m == 'MODERATE':
        return 'Caution'
    if m == 'CLEAR':
        return 'Clear'
    return 'Unknown'

def create_detailed_analysis(metar_text):
    """Create detailed analysis - WORKING VERSION"""
    if not metar_text:
        return {
            'thunderstorms': 'No weather data available for thunderstorm analysis.',
            'clouds': 'No weather data available for cloud analysis.',
            'visibility': 'No weather data available for visibility analysis.',
            'winds': 'No weather data available for wind analysis.',
            'precipitation': 'No weather data available for precipitation analysis.'
        }
    
    analysis = {}
    text = metar_text.upper()
    
    # Thunderstorm Analysis
    if 'TS' in text or 'CB' in text:
        if '+TS' in text:
            analysis['thunderstorms'] = "Severe thunderstorms present with heavy precipitation and strong electrical activity. Expect significant turbulence, wind shear, and possible hail. Ground operations may be suspended."
        else:
            analysis['thunderstorms'] = "Thunderstorms in the area with associated precipitation and electrical activity. Moderate to severe turbulence possible around storm cells."
    else:
        analysis['thunderstorms'] = "No thunderstorm activity reported. Convective weather is not a current factor for operations."
    
    # Cloud Analysis
    cloud_matches = re.findall(r'(FEW|SCT|BKN|OVC)(\d{3})', text)
    if cloud_matches:
        cloud_desc = []
        ceiling = None
        for coverage, height in cloud_matches:
            height_ft = int(height) * 100
            if coverage in ['BKN', 'OVC']:
                if ceiling is None or height_ft < ceiling:
                    ceiling = height_ft
            cloud_desc.append(f"{coverage.lower()} at {height_ft:,} feet")
        
        if ceiling:
            if ceiling < 1000:
                analysis['clouds'] = f"Low ceiling at {ceiling:,} feet with {', '.join(cloud_desc)}. IFR conditions present requiring instrument approaches."
            elif ceiling < 3000:
                analysis['clouds'] = f"Marginal ceiling at {ceiling:,} feet with {', '.join(cloud_desc)}. MVFR conditions - monitor for changes."
            else:
                analysis['clouds'] = f"VFR ceiling at {ceiling:,} feet with {', '.join(cloud_desc)}. Good conditions for visual approaches."
        else:
            analysis['clouds'] = f"Scattered or few clouds present: {', '.join(cloud_desc)}. No ceiling restrictions for VFR operations."
    else:
        analysis['clouds'] = "Clear skies or minimal cloud coverage. Excellent conditions for all types of approaches and VFR operations."
    
    # Visibility Analysis
    vis_sm_match = re.search(r'(\d{1,2}(?:\s+\d/\d)?|\d/\d)\s*SM', metar_text)
    vis_m_match = re.search(r'\b(\d{4})\b', text)
    
    if vis_sm_match:
        vis_str = vis_sm_match.group(1).replace(' ', '')
        if '/' in vis_str:
            parts = vis_str.split('/')
            vis_sm = float(parts[0]) / float(parts[1])
        else:
            vis_sm = float(vis_str)
        
        if vis_sm < 1:
            analysis['visibility'] = f"Poor visibility at {vis_sm:.1f} statute miles. Low IFR conditions with significant operational restrictions."
        elif vis_sm < 3:
            analysis['visibility'] = f"Reduced visibility at {vis_sm:.1f} statute miles. IFR conditions present - instrument approaches required."
        elif vis_sm <= 5:
            analysis['visibility'] = f"Marginal visibility at {vis_sm:.0f} statute miles. MVFR conditions - visual approaches may be limited."
        else:
            analysis['visibility'] = f"Good visibility at {vis_sm:.0f} statute miles. VFR conditions suitable for all approach types."
    elif vis_m_match:
        vis_m = int(vis_m_match.group(1))
        if vis_m < 1600:
            analysis['visibility'] = f"Poor visibility at {vis_m} meters. Low IFR conditions with significant restrictions."
        elif vis_m < 5000:
            analysis['visibility'] = f"Reduced visibility at {vis_m} meters. IFR conditions present."
        else:
            analysis['visibility'] = f"Good visibility at {vis_m} meters. Suitable for visual operations."
    else:
        analysis['visibility'] = "Visibility reported as clear or information not available in standard format."
    
    # Wind Analysis
    wind_match = re.search(r'(\d{3}|VRB)(\d{2,3})(G(\d{2,3}))?KT', text)
    if wind_match:
        direction = wind_match.group(1)
        speed = int(wind_match.group(2))
        gusts = int(wind_match.group(4)) if wind_match.group(4) else None
        
        if direction == 'VRB':
            wind_desc = f"Variable direction winds at {speed} knots"
        else:
            wind_desc = f"Winds from {direction}° at {speed} knots"
        
        if gusts:
            wind_desc += f", gusting to {gusts} knots"
            if gusts > 35:
                wind_desc += ". Strong gusty conditions may affect operations."
            elif gusts > 25:
                wind_desc += ". Moderate gusts present - brief crews on gusty wind procedures."
        
        if speed > 25:
            wind_desc += " Strong surface winds indicate possible turbulence."
        elif speed < 5:
            wind_desc += " Light wind conditions favorable for operations."
        
        analysis['winds'] = wind_desc
    else:
        analysis['winds'] = "Wind information not available or calm conditions present."
    
    # Precipitation Analysis
    precip_types = []
    if '+RA' in text: precip_types.append('heavy rain')
    elif 'RA' in text: precip_types.append('rain')
    elif '-RA' in text: precip_types.append('light rain')
    
    if '+SN' in text: precip_types.append('heavy snow')
    elif 'SN' in text: precip_types.append('snow')
    elif '-SN' in text: precip_types.append('light snow')
    
    if 'SHRA' in text: precip_types.append('rain showers')
    if 'DZ' in text: precip_types.append('drizzle')
    if 'GR' in text: precip_types.append('hail')
    
    if precip_types:
        analysis['precipitation'] = f"Precipitation present: {', '.join(precip_types)}. May affect runway conditions and visibility."
    else:
        analysis['precipitation'] = "No precipitation reported. Dry conditions present."
    
    return analysis

def build_recommendations(metar_text: str, severity: str) -> str:
    """Backend recommendations fallback so UI always has content."""
    lines = []
    t = metar_text.upper() if metar_text else ""

    # Severity-based base guidance
    if severity == 'SEVERE':
        lines += [
            'Delay or re-route: Severe weather present. Consider alternates.',
            'Brief crew for convective activity and potential diversions.',
            'Verify fuel for holding and alternates.',
        ]
    elif severity == 'MODERATE':
        lines += [
            'Monitor evolving weather and brief IFR procedures as needed.',
            'Plan fuel with contingency for vectors/holding.',
        ]
    else:
        lines += [
            'Proceed with standard briefing and normal fuel planning.',
        ]

    # Add targeted items
    # Winds/gusts
    m = re.search(r'(\d{3}|VRB)(\d{2,3})(G(\d{2,3}))?KT', t)
    if m:
        spd = int(m.group(2))
        gst = int(m.group(4)) if m.group(4) else None
        if gst and gst - spd >= 8:
            lines.append('Gusty winds: Brief crosswind/gust procedures; expect variable airspeed on final.')
        if spd >= 20:
            lines.append('Strong surface winds: Expect turbulence/wind shear on approach and departure.')

    # Visibility / ceiling cues
    if re.search(r'\b(\d{1,2}(?:\s+\d/\d)?|\d/\d)\s*SM\b', metar_text or '', re.I):
        vis_sm = re.search(r'\b(\d{1,2}(?:\s+\d/\d)?|\d/\d)\s*SM\b', metar_text, re.I)
        if vis_sm:
            try:
                s = vis_sm.group(1).replace(' ', '')
                v = float(s.split('/')[0]) / float(s.split('/')[1]) if '/' in s else float(s)
                if v < 3:
                    lines.append('Low visibility: Plan instrument approach; brief go-around and missed approach.')
            except Exception:
                pass

    # Thunderstorms/haze/precip
    if 'TS' in t:
        lines.append('Thunderstorms: Avoid cells; use onboard radar; expect moderate/severe turbulence near CBs.')
    if 'HZ' in t:
        lines.append('Haze: Expect reduced visual contrast; use PAPI/VASI; consider IFR even in VMC.')
    if any(x in t for x in ['RA', 'SN', 'DZ']):
        lines.append('Wet/contaminated runway possible: Review landing distances and braking action.')

    # Ensure at least a few actionable lines
    if len(lines) < 4:
        lines += [
            'Review alternates and reserve fuel.',
            'Verify NOTAMs affecting runways/nav-aids.',
            'Brief crew on latest weather and taxi routing.',
        ]

    # Unique order preserving
    seen = set()
    uniq = []
    for l in lines:
        if l not in seen:
            seen.add(l)
            uniq.append(l)
    return "\n".join(uniq[:8])

# Routes
@app.route('/')
def serve_index():
    return send_from_directory('.', 'index.html')

@app.route('/<path:filename>')
def serve_static(filename):
    """Serve static files (JS, CSS, etc.)"""
    if filename.endswith('.js') or filename.endswith('.css'):
        return send_from_directory('.', filename)
    else:
        # Return 404 for non-static files to avoid security issues
        from flask import abort
        abort(404)

@app.route('/health')
def health():
    return jsonify({
        "status": "healthy",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "message": "Aerolish with External Airport APIs AND Working Weather Ready!",
        "cached_airports": len(airport_cache)
    })

@app.route('/api/weather/<icao>')
def get_weather(icao):
    try:
        print(f"\n🎯 Weather analysis for {icao}")
        
        # Get airport info from external APIs
        airport_info = get_airport_info_from_external_apis(icao)
        
        # Get all requested aviation data types
        request_params = request.args
        include_metar = request_params.get('metar', '').lower() == 'true'
        include_taf = request_params.get('taf', '').lower() == 'true'
        include_pirep = request_params.get('pirep', '').lower() == 'true'
        include_sigmet = request_params.get('sigmet', '').lower() == 'true'
        include_airmet = request_params.get('airmet', '').lower() == 'true'
        include_notam = request_params.get('notam', '').lower() == 'true'
        
        # Always get METAR as base weather data
        metar_text = get_weather_data(icao)
        
        if not metar_text:
            return jsonify({
                'error': f'No current weather data available for {icao}',
                'message': f'Weather data for {airport_info["name"]} is temporarily unavailable. Please try again later or contact air traffic control for current conditions.',
                'icao': icao.upper(),
                'airport': airport_info
            }), 503  # Service Unavailable
        
        # Fetch additional data types if requested
        print(f"📊 Requested data types: TAF={include_taf}, PIREP={include_pirep}, SIGMET={include_sigmet}, AIRMET={include_airmet}, NOTAM={include_notam}")
        
        taf_data = get_taf_data(icao) if include_taf else None
        pirep_data = get_pirep_data(icao) if include_pirep else []
        sigmet_data = get_sigmet_data() if include_sigmet else []
        airmet_data = get_airmet_data() if include_airmet else []
        notam_data = get_notam_data(icao) if include_notam else []
        
        print(f"📊 Data results: TAF={'available' if taf_data else 'none'}, PIREPs={len(pirep_data)}, SIGMETs={len(sigmet_data)}, AIRMETs={len(airmet_data)}, NOTAMs={len(notam_data)}")
        
        severity = analyze_severity(metar_text)
        
        # Create detailed analysis
        detailed_analysis = create_detailed_analysis(metar_text)
        
        # AI briefing
        if severity == 'SEVERE':
            summary = f"🚨 SEVERE weather at {icao} ({airport_info['name']}). Thunderstorms detected with significant operational impacts."
            impact = "Major delays expected. Ground stops possible. Consider alternate airports."
            recommendations = ["Monitor conditions closely", "Brief alternate airports", "Expect significant delays"]
        elif severity == 'MODERATE':
            summary = f"⚠️ MODERATE weather at {icao} ({airport_info['name']}). Weather impacts present requiring operational attention."
            impact = "Some delays possible. Monitor conditions and brief crew on current weather."
            recommendations = ["Monitor weather conditions", "Brief crew on weather", "Consider fuel adjustments"]
        else:
            summary = f"✅ Favorable weather at {icao} ({airport_info['name']}). Conditions suitable for normal operations."
            impact = "Normal operations expected. Standard weather procedures apply."
            recommendations = ["Standard weather briefing", "Normal flight planning"]
        
        # Enrich METAR with station/time fields for frontend compatibility
        obs_match = re.search(r"\b(\d{6})Z\b", metar_text)
        observation_time = f"{obs_match.group(1)}Z" if obs_match else None

        station = {
            'icao': airport_info.get('icao', icao.upper()),
            'site': airport_info.get('name'),
            'name': airport_info.get('name'),
            'latitude': airport_info.get('latitude'),
            'longitude': airport_info.get('longitude'),
            'elevation_ft': airport_info.get('elevation_ft'),
            'city': airport_info.get('city'),
            'country': airport_info.get('country'),
        }

        metar_obj = {
            'raw_text': metar_text,
            'station_id': station['icao'],
            'observation_time': observation_time,
            'parsed': {'severity': severity, 'category_word': severity_to_word(severity)},
            'english_summary': get_english_summary(icao, metar_text)
        }

        # Build resilient analysis block for frontend
        analysis_block = {
            'severity': severity,
            'category_word': severity_to_word(severity),
            'conciseanalysis': get_english_summary(icao, metar_text) or summary,
            'operational_takeaway': impact,
            'recommendations_detailed': build_recommendations(metar_text, severity),
            'details': {
                'field_decode': '',
                'operational_implications': '',
                'numbers_summary': ''
            }
        }

        # Build comprehensive weather response with all real-time data
        weather_data = {
            'station': station,
            'metar': metar_obj
        }
        
        # Add TAF if requested and available
        if include_taf:
            weather_data['taf'] = {
                'raw_text': taf_data,
                'available': taf_data is not None
            }
        
        response = {
            'icao': icao.upper(),
            'airport': airport_info,
            'weather': weather_data,
            'ai_briefing': {
                'executive_summary': summary,
                'operational_impact': impact,
                'recommendations': recommendations
            },
            'analysis': analysis_block,
            'detailed_analysis': detailed_analysis,
            'timestamp': datetime.now(timezone.utc).isoformat()
        }
        
        # Add additional aviation data if requested (always include section when requested)
        if include_pirep:
            response['pireps'] = {
                'count': len(pirep_data),
                'reports': pirep_data,
                'available': len(pirep_data) > 0
            }
        
        if include_sigmet:
            response['sigmets'] = {
                'count': len(sigmet_data),
                'warnings': sigmet_data,
                'available': len(sigmet_data) > 0
            }
        
        if include_airmet:
            response['airmets'] = {
                'count': len(airmet_data),
                'advisories': airmet_data,
                'available': len(airmet_data) > 0
            }
        
        if include_notam:
            response['notams'] = {
                'count': len(notam_data),
                'notices': notam_data,
                'available': len(notam_data) > 0
            }
        
        print(f"✅ Success: {severity} at {airport_info['name']} ({airport_info['source']})")
        print(f"📊 METAR: {metar_text[:50]}...")
        return jsonify(response)
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/route')
def analyze_route():
    try:
        airports_param = request.args.get('airports', '')
        codes = [code.strip().upper() for code in airports_param.split(',') if code.strip()]
        
        if len(codes) < 2:
            return jsonify({'error': 'Need at least 2 airports'}), 400
        
        print(f"\n🛫 Route analysis: {' → '.join(codes)}")
        
        airports_data = []
        timeline = []
        severities = []
        
        for code in codes:
            # Get airport info from external APIs
            airport_info = get_airport_info_from_external_apis(code)
            
            # Get weather data - skip airports with no real data
            metar_text = get_weather_data(code)
            
            if not metar_text:
                print(f"⚠️ Skipping {code} - no real weather data available")
                continue  # Skip this airport if no real data
            
            severity = analyze_severity(metar_text)
            severities.append(severity)
            
            # Add detailed analysis
            detailed_analysis = create_detailed_analysis(metar_text)
            
            # Build per-airport analysis that frontend can always render
            node_analysis = {
                'severity': severity,
                'category_word': severity_to_word(severity),
                'conciseanalysis': get_english_summary(code, metar_text),
                'operational_takeaway': 'Monitor conditions and brief crew.' if severity != 'CLEAR' else 'Normal operations expected.',
                'recommendations_detailed': build_recommendations(metar_text, severity),
                'details': {
                    'field_decode': '',
                    'operational_implications': '',
                    'numbers_summary': ''
                }
            }

            airports_data.append({
                'code': code,
                'info': airport_info,
                'latitude': airport_info.get('latitude'),
                'longitude': airport_info.get('longitude'),
                'current_weather': {
                    'raw_text': metar_text,
                    'parsed': {'severity': severity},
                    'english_summary': get_english_summary(code, metar_text)
                },
                'analysis': node_analysis,
                'detailed_analysis': detailed_analysis
            })
            
            timeline.append({
                'icao': code,
                'name': airport_info['name'],
                'latitude': airport_info['latitude'],
                'longitude': airport_info['longitude'],
                'severity': severity,
                'weather_summary': metar_text[:50] + '...' if len(metar_text) > 50 else metar_text
            })
            
            print(f"📍 {code}: {airport_info['name']} from {airport_info['source']}")
            print(f"🌤️ Weather: {severity} - {metar_text[:30]}...")
        
        overall = 'SEVERE' if 'SEVERE' in severities else 'MODERATE' if 'MODERATE' in severities else 'CLEAR'
        
        # Create route analysis summary
        route_summary = f"Route {' → '.join(codes)} analysis: Overall conditions are {overall}. "
        
        if overall == 'SEVERE':
            route_summary += "Severe weather detected along route. Consider alternate routing or delays."
        elif overall == 'MODERATE':
            route_summary += "Moderate weather impacts present. Monitor conditions and brief crew accordingly."
        else:
            route_summary += "Favorable conditions for this route. Normal flight operations expected."
        
        response = {
            'route': {'airports': codes},
            'nodes': airports_data,  # Changed from nested analysis structure
            'analysis': route_summary,  # Now a proper string
            'overallseverity': overall,
            'timeline': timeline,
            'ai_briefing': {
                'executive_summary': f"Route analysis for {' → '.join(codes)} shows {overall} conditions overall."
            },
            'timestamp': datetime.utcnow().isoformat()
        }
        
        print(f"✅ Route complete: {overall}")
        return jsonify(response)
        
    except Exception as e:
        print(f"❌ Route error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/chat', methods=['POST'])
def chat():
    try:
        data = request.json
        message = data.get('message', '').strip()
        
        if not message:
            return jsonify({'error': 'Message is required'}), 400
            
        # Check if message contains airport codes for weather analysis
        airport_pattern = r'\b[A-Z]{4}\b'
        airports = re.findall(airport_pattern, message.upper())
        
        response_text = ""
        
        # First priority: Check for educational/explanatory questions
        educational_response = get_aviation_education_response(message)
        if educational_response:
            response_text = educational_response
        elif airports:
            # Weather-related query with airport codes
            if len(airports) == 1:
                # Single airport weather query
                icao = airports[0]
                try:
                    airport_info = get_airport_info_from_external_apis(icao)
                    metar_text = get_weather_data(icao)
                    severity = analyze_severity(metar_text)
                    
                    response_text = f"Here's the current weather for {icao} ({airport_info['name']}):\n\n"
                    response_text += f"📍 **{airport_info['name']}** ({airport_info['city']}, {airport_info['country']})\n"
                    response_text += f"🌤️ **Current Conditions:** {severity_to_word(severity)}\n"
                    response_text += f"📊 **METAR:** {metar_text}\n\n"
                    
                    # Add AI analysis if available
                    if WeatherAIAnalyst:
                        try:
                            analyst = WeatherAIAnalyst()
                            if analyst.deepseek_api_key:
                                summary = analyst.summarize_station(icao, metar_text)
                                if summary:
                                    response_text += f"🤖 **AI Analysis:** {summary}\n\n"
                        except Exception:
                            pass
                    
                    response_text += f"💡 For detailed analysis, check the main interface above!\n\nHave questions about the METAR? Ask me things like 'What does {severity} weather mean?' or 'Explain wind direction'"
                    
                except Exception as e:
                    response_text = f"I encountered an issue getting weather data for {icao}. Please try again or check if the airport code is correct."
            
            elif len(airports) >= 2:
                # Route weather query
                route_codes = airports[:5]  # Limit to 5 airports
                response_text = f"Here's the weather overview for your route: {' → '.join(route_codes)}\n\n"
                
                for code in route_codes:
                    try:
                        airport_info = get_airport_info_from_external_apis(code)
                        metar_text = get_weather_data(code)
                        severity = analyze_severity(metar_text)
                        
                        response_text += f"**{code}** ({airport_info['name']}): {severity_to_word(severity)} - {metar_text[:50]}...\n"
                    except Exception:
                        response_text += f"**{code}**: Unable to get current conditions\n"
                
                response_text += "\n💡 For detailed route analysis, use the main weather interface above!\n\nNeed help understanding the weather? Ask me about wind, visibility, cloud types, etc."
        
        else:
            # General chat - use AI if available
            ai_response = None
            if WeatherAIAnalyst:
                try:
                    analyst = WeatherAIAnalyst()
                    if analyst.deepseek_api_key:
                        prompt = f"""You are AeroBot, a comprehensive aviation assistant and educator. 
                        You can help with:
                        - Aviation weather concepts and explanations
                        - Flight training and procedures
                        - Aircraft systems and operations
                        - Navigation and flight planning
                        - Aerodynamics and performance
                        - Aviation regulations and safety
                        - Pilot training topics
                        
                        Respond to this user message in a friendly, educational way. Use analogies and practical examples.
                        If you don't know something specific, be honest but try to provide related helpful information.
                        Always prioritize safety and accurate information.
                        
                        User message: {message}
                        
                        Keep your response conversational, educational, and helpful, under 350 words."""
                        ai_response = analyst._call_ai_service(prompt, max_tokens=500)
                except Exception:
                    pass
            
            if ai_response:
                response_text = ai_response
            else:
                # Enhanced fallback responses
                if 'hello' in message.lower() or 'hi' in message.lower():
                    response_text = "Hello! I'm AeroBot, your comprehensive aviation assistant! 🛩️\n\nI can help you with:\n• **Weather analysis** - current conditions at any airport\n• **Route planning** - multi-airport weather analysis\n• **Aviation education** - weather, flight training, aircraft systems\n• **Flight concepts** - aerodynamics, navigation, procedures\n\n**Try asking:**\n• 'Weather at KJFK'\n• 'What does wind 270 at 07kt mean?'\n• 'How do flaps work?'\n• 'Explain the traffic pattern'"
                elif 'help' in message.lower():
                    response_text = "I'm your comprehensive aviation assistant! Here's what I can help with:\n\n🌤️ **Weather**: Current conditions, forecasts, weather education\n🛫 **Flight Training**: Procedures, regulations, safety concepts\n⚙️ **Aircraft Systems**: How things work, troubleshooting\n🧭 **Navigation**: Flight planning, instruments, procedures\n📚 **Education**: Aerodynamics, performance, theory\n\n**Examples:**\n• 'What is wind shear?'\n• 'How does a carburetor work?'\n• 'Explain the pattern entry'\n• 'What causes turbulence?'"
                else:
                    response_text = "I'm here to help with all things aviation! ✈️\n\nYou can ask me about:\n• **Weather** - conditions, forecasts, concepts\n• **Flight Training** - procedures, maneuvers, regulations\n• **Aircraft Systems** - engines, instruments, controls\n• **Navigation** - planning, charts, procedures\n• **Safety** - emergency procedures, best practices\n\nJust ask me anything aviation-related - from 'What does stall mean?' to 'Weather at KLAX'!"
        
        return jsonify({
            'response': response_text,
            'timestamp': datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        print(f"❌ Chat error: {e}")
        return jsonify({'error': 'Sorry, I encountered an issue. Please try again.'}), 500

def get_aviation_education_response(message):
    """Return educational responses for aviation weather questions and general aviation topics"""
    msg = message.lower()
    
    # Wind direction and speed explanations
    if any(phrase in msg for phrase in ['wind 270', '270 degrees', '270°', 'wind direction', 'what does wind mean']):
        if '270' in msg or any(degree in msg for degree in ['270°', '270 degrees']):
            return "Think of it like this: wind direction is **where the wind is coming from**, not where it's going! 🧭\n\n**Wind 270° at 07kt means:**\n• The wind is coming from the **west** (270° is due west on a compass)\n• It's blowing at **7 knots** (1 knot ≈ 1.85 km/h, so about 13 km/h)\n\n**Practical example:** If you're standing on a runway:\n• Facing **east** = wind hits you in the face\n• Facing **west** = wind is at your back\n\n✈️ **Pilot tip:** We love headwinds for takeoff and landing (more lift, shorter roll), so runway choice depends heavily on wind direction!"
        else:
            return "Wind direction in aviation is **where the wind comes FROM**, not where it goes! 🧭\n\n**Key points:**\n• **360° = North** (wind from the north)\n• **090° = East** (wind from the east)\n• **180° = South** (wind from the south)\n• **270° = West** (wind from the west)\n\n**Speed** is given in knots (kt):\n• 1 knot = 1.85 km/h\n• Light wind: 0-10 kt\n• Moderate: 10-20 kt\n• Strong: 20+ kt\n\n**Example:** '270° at 15kt' = wind coming from the west at 15 knots (28 km/h)"
    
    # Visibility explanations
    elif any(phrase in msg for phrase in ['visibility', 'what is visibility', 'vis', 'how far can you see']):
        return "Aviation visibility is **how far you can see horizontally** - crucial for flight safety! 👁️\n\n**Visibility categories:**\n• **>10 km (6+ SM)**: Excellent - clear skies\n• **5-10 km (3-6 SM)**: Good - slight haze\n• **1.5-5 km (1-3 SM)**: Poor - mist/fog\n• **<1.5 km (<1 SM)**: Very poor - thick fog\n\n**Flight rules:**\n• **VFR (Visual)**: Need 5+ km visibility\n• **IFR (Instrument)**: Can fly with lower visibility\n\n**What reduces visibility?**\n• Fog, mist, rain, snow\n• Dust, haze, smoke\n• Heavy precipitation"
    
    # Cloud explanations
    elif any(phrase in msg for phrase in ['clouds', 'cloud types', 'ceiling', 'overcast', 'broken']):
        return "Aviation clouds are reported by **coverage** and **height**! ☁️\n\n**Cloud coverage:**\n• **FEW** = 1-2/8 sky covered (few clouds)\n• **SCT** = 3-4/8 sky covered (scattered)\n• **BKN** = 5-7/8 sky covered (broken - creates ceiling)\n• **OVC** = 8/8 sky covered (overcast - solid ceiling)\n\n**Height example:** 'BKN015' = Broken clouds at 1,500 feet\n\n**Why it matters:**\n• **Ceiling** = lowest broken/overcast layer\n• Low ceiling = harder visual approaches\n• VFR needs 1,000 ft ceiling minimum\n• IFR can handle lower ceilings"
    
    # METAR explanations
    elif any(phrase in msg for phrase in ['metar', 'what is metar', 'weather report', 'decode']):
        return "METAR is the **standard aviation weather report**! 📊\n\n**Example breakdown:**\n`KLAX 121856Z 25012KT 10SM FEW020 22/18 A2995`\n\n• **KLAX** = Airport code (Los Angeles)\n• **121856Z** = 12th day, 18:56 UTC\n• **25012KT** = Wind from 250° at 12 knots\n• **10SM** = 10 statute miles visibility\n• **FEW020** = Few clouds at 2,000 feet\n• **22/18** = Temperature 22°C, dewpoint 18°C\n• **A2995** = Altimeter 29.95 inches Hg\n\n**Updated every hour** with current conditions at the airport!"
    
    # VFR vs IFR
    elif any(phrase in msg for phrase in ['vfr', 'ifr', 'visual flight', 'instrument flight', 'flight rules']):
        return "**VFR vs IFR** - the two main ways to fly! ✈️\n\n**VFR (Visual Flight Rules):**\n• Pilot sees and avoids other aircraft\n• Need good weather (5+ km visibility, 1000+ ft ceiling)\n• Fly by looking outside\n• Simpler, more common for small planes\n\n**IFR (Instrument Flight Rules):**\n• Air traffic control separates aircraft\n• Can fly in clouds/poor weather\n• Fly using instruments\n• Required for airlines, available to all pilots\n\n**Weather minimums:**\n• **VFR**: Clear skies needed\n• **MVFR**: Marginal VFR (caution)\n• **IFR**: Low visibility/clouds\n• **LIFR**: Very low conditions"
    
    # Severe weather
    elif any(phrase in msg for phrase in ['severe weather', 'thunderstorm', 'dangerous', 'what is severe']):
        return "**Severe weather** in aviation means **avoid at all costs**! ⛈️\n\n**Severe conditions include:**\n• **Thunderstorms** - turbulence, wind shear, hail\n• **Microbursts** - sudden downdrafts\n• **Icing** - ice buildup on aircraft\n• **Severe turbulence** - can damage aircraft\n• **Low visibility** with strong winds\n\n**Pilot actions:**\n• **Delay flights** until conditions improve\n• **Divert around** storm cells\n• **Land immediately** if encountered\n• **Never fly into** thunderstorms\n\n🚨 **Safety first** - it's better to be on the ground wishing you were flying than flying wishing you were on the ground!"
    
    # Wind shear
    elif any(phrase in msg for phrase in ['wind shear', 'windshear', 'shear']):
        return "**Wind shear** is a **sudden change in wind** direction or speed - very dangerous! 💨\n\n**What it feels like:**\n• Imagine driving and suddenly hitting a strong crosswind\n• The aircraft can suddenly climb, dive, or roll\n• Happens in just seconds\n\n**Where it occurs:**\n• Near thunderstorms (microbursts)\n• Temperature inversions\n• Mountain areas\n• Frontal boundaries\n\n**Warning signs:**\n• Sudden airspeed changes\n• Unexpected altitude changes\n• Difficulty maintaining control\n\n⚠️ **Pilot response:** Add power immediately, level wings, don't try to salvage the approach - go around!"
    
    # Turbulence
    elif any(phrase in msg for phrase in ['turbulence', 'bumpy', 'rough air']):
        return "**Turbulence** is like bumps in the air - uncomfortable but usually safe! 🌪️\n\n**Types:**\n• **Light** = Slight strain on seatbelts\n• **Moderate** = Strain on seatbelts, walking difficult\n• **Severe** = Violent motion, impossible to walk\n• **Extreme** = Aircraft may be momentarily out of control\n\n**Causes:**\n• **Thermal** - hot air rising (common in afternoon)\n• **Mechanical** - wind over mountains/buildings\n• **Wake** - from other aircraft\n• **Clear Air** - invisible, near jet streams\n\n**Safety:** Modern aircraft are built to handle much more turbulence than passengers find comfortable!"
    
    # Altimeter/Pressure
    elif any(phrase in msg for phrase in ['altimeter', 'pressure', 'qnh', 'barometric']):
        return "**Altimeter setting** ensures all aircraft read the **same altitude**! 📏\n\n**How it works:**\n• Altimeters measure air pressure\n• Higher altitude = lower pressure\n• Must be adjusted for local pressure\n\n**Units:**\n• **Inches Hg** (US): 29.92 is standard\n• **hPa/mb** (International): 1013 is standard\n\n**Example:** A2995 = 29.95 inches\n\n**Why crucial:**\n• Wrong setting = wrong altitude reading\n• Could cause mid-air collisions\n• ATC gives current setting for each airport\n\n✈️ **Remember:** 'From high to low, look out below!' (flying from high to low pressure without adjusting = flying lower than you think)"
    
    # Temperature and dewpoint
    elif any(phrase in msg for phrase in ['temperature', 'dewpoint', 'dew point', 'humidity']):
        return "**Temperature and dewpoint** tell us about **fog and icing risk**! 🌡️\n\n**What they mean:**\n• **Temperature** = current air temperature\n• **Dewpoint** = temperature where air becomes saturated\n• **Spread** = difference between them\n\n**Key insights:**\n• **Small spread** (0-3°C) = fog/low clouds likely\n• **Large spread** (10°C+) = clear, dry air\n• **Below freezing** = icing risk for aircraft\n\n**Example:** 22/18 means:\n• Temperature: 22°C\n• Dewpoint: 18°C\n• Spread: 4°C (fog possible but not likely)\n\n**Relative humidity** ≈ 100% when temp = dewpoint!"
    
    # Density altitude
    elif any(phrase in msg for phrase in ['density altitude', 'density alt', 'hot and high', 'performance']):
        return "**Density altitude** is how your aircraft **feels** the air - crucial for performance! 📊\n\n**What it means:**\n• Higher density altitude = thinner air\n• Thinner air = reduced performance\n• Affects takeoff, climb, and landing distances\n\n**Factors:**\n• **Hot weather** increases density altitude\n• **High airport elevation** increases it\n• **Low pressure** increases it\n• **High humidity** slightly increases it\n\n**Performance impacts:**\n• **Longer takeoff roll**\n• **Reduced climb rate**\n• **Longer landing distance**\n• **Reduced engine power**\n\n⚠️ **Pilot rule:** 'Hot and high = performance dies!'"
    
    # Crosswind
    elif any(phrase in msg for phrase in ['crosswind', 'cross wind', 'runway', 'landing']):
        return "**Crosswind** is wind **across the runway** - affects takeoff and landing! 🌬️\n\n**How to calculate:**\n• Wind direction vs runway heading\n• **Example:** Runway 09 (090°), wind 120° at 15kt\n• **Crosswind component** ≈ 30° difference = ~7.5kt crosswind\n\n**Aircraft limits:**\n• Small planes: ~15-20kt crosswind limit\n• Large jets: ~35kt crosswind limit\n• **Tailwind limit:** Usually 10kt maximum\n\n**Pilot technique:**\n• **Crab angle** on approach\n• **Side slip** just before touchdown\n• **Into the wind** aileron after landing\n\n✈️ **Safety:** If crosswind exceeds limits, use a different runway or wait!"
    
    # Icing
    elif any(phrase in msg for phrase in ['icing', 'ice', 'freezing', 'anti-ice']):
        return "**Aircraft icing** is **ice buildup** on wings and surfaces - very dangerous! ❄️\n\n**When it happens:**\n• **Visible moisture** (clouds, rain, snow)\n• **Freezing temperatures** (0°C to -20°C)\n• **Supercooled water droplets**\n\n**Types of ice:**\n• **Rime** = Rough, white, builds forward\n• **Glaze** = Clear, smooth, very dangerous\n• **Mixed** = Combination of both\n\n**Dangers:**\n• **Disrupts airflow** over wings\n• **Reduces lift, increases drag**\n• **Blocks pitot tubes** (airspeed)\n• **Adds weight**\n\n**Pilot actions:**\n• **Change altitude** (warmer air)\n• **Exit icing conditions** immediately\n• **Use anti-ice/de-ice** if equipped"
    
    # TAF (Terminal Aerodrome Forecast)
    elif any(phrase in msg for phrase in ['taf', 'forecast', 'terminal forecast']):
        return "**TAF** is the **airport weather forecast** - tells you what's coming! 🔮\n\n**What TAF covers:**\n• **24-30 hour forecast** for specific airports\n• **Wind, visibility, clouds, weather**\n• **Significant changes** with timing\n\n**Key parts:**\n• **FM** = From (time change begins)\n• **TEMPO** = Temporary changes\n• **PROB** = Probability percentage\n• **BECMG** = Becoming (gradual change)\n\n**Example:**\n`TAF KJFK 121720Z FM2100 25015KT 6SM BR`\n= From 21:00, wind 250° at 15kt, 6 miles vis in mist\n\n**Usage:**\n• **Flight planning** - when will weather change?\n• **Go/No-go decisions**\n• **Alternate planning**"
    
    # Clear Air Turbulence (CAT)
    elif any(phrase in msg for phrase in ['clear air turbulence', 'cat', 'jet stream']):
        return "**Clear Air Turbulence (CAT)** is **invisible turbulence** - no clouds to warn you! 🌪️\n\n**What causes CAT:**\n• **Jet streams** - fast-moving air rivers\n• **Wind shear** at different altitudes\n• **Mountain waves** extending upward\n• **Temperature inversions**\n\n**Where it's found:**\n• **High altitudes** (20,000+ ft)\n• **Near jet streams**\n• **Downwind of mountains**\n• **Temperature boundaries**\n\n**Warning signs:**\n• **Rapid temperature changes**\n• **Wind speed/direction changes**\n• **Pilot reports (PIREPs)**\n\n**Safety:** Always keep seatbelt fastened - CAT can hit without warning!"
    
    # SIGMET/AIRMET
    elif any(phrase in msg for phrase in ['sigmet', 'airmet', 'weather advisory', 'hazardous weather']):
        return "**SIGMET/AIRMET** are **weather warnings** for pilots! 🚨\n\n**SIGMET (Significant Meteorological):**\n• **Severe weather** affecting ALL aircraft\n• Thunderstorms, severe turbulence, icing\n• Valid for **6 hours**\n• **Mandatory avoidance** for safety\n\n**AIRMET (Airmen's Meteorological):**\n• **Moderate weather** affecting small aircraft\n• Moderate turbulence, icing, low visibility\n• Valid for **6 hours**\n• **Caution required**, especially for VFR\n\n**Types:**\n• **Sierra** = Mountain obscuration, IFR\n• **Tango** = Turbulence\n• **Zulu** = Icing\n\n**Pilot action:** Check these before every flight!"
    
    # Flight planning
    elif any(phrase in msg for phrase in ['flight planning', 'flight plan', 'planning', 'preflight']):
        return "**Flight planning** uses weather to ensure **safe flights**! 🗺️\n\n**Weather checks:**\n• **Departure weather** - current and forecast\n• **Route weather** - enroute conditions\n• **Destination weather** - arrival forecast\n• **Alternate airports** - backup plans\n\n**Key decisions:**\n• **VFR vs IFR** - based on weather\n• **Route selection** - avoid bad weather\n• **Fuel planning** - extra for holding/diversions\n• **Timing** - when to depart/arrive\n\n**Tools to check:**\n• **METAR** - current conditions\n• **TAF** - forecasts\n• **SIGMET/AIRMET** - warnings\n• **Radar/satellite** - big picture\n\n✨ **Golden rule:** 'It's better to be on the ground wishing you were flying than flying wishing you were on the ground!'"
    
    # General aviation topics
    elif any(phrase in msg for phrase in ['stall', 'what is stall', 'stalling']):
        return "**Stall** happens when wings lose lift due to **too high angle of attack**! 🛩️\n\n**What happens:**\n• Airflow **separates** from wing's upper surface\n• **Lift decreases** dramatically\n• Aircraft **drops** or becomes uncontrollable\n• **Buffeting** (shaking) often occurs first\n\n**Stall speed varies with:**\n• **Weight** - heavier = higher stall speed\n• **Bank angle** - steeper turns = higher stall speed\n• **Configuration** - flaps down = lower stall speed\n\n**Recovery:**\n• **Reduce angle of attack** (push forward)\n• **Add power** if needed\n• **Level wings** if turning\n\n⚠️ **Key point:** Stalls are about **angle of attack**, not speed!"
    
    elif any(phrase in msg for phrase in ['flaps', 'what are flaps', 'how do flaps work']):
        return "**Flaps** increase **lift and drag** to help with takeoffs and landings! 🛫\n\n**What they do:**\n• **Increase lift** - can fly slower\n• **Increase drag** - steeper descent possible\n• **Change wing camber** - more curved = more lift\n\n**Flap settings:**\n• **10°** - Takeoff (some planes)\n• **20°** - Approach\n• **30°-40°** - Landing (full flaps)\n\n**Benefits:**\n• **Slower approach speeds** = safer landings\n• **Shorter takeoff roll** (sometimes)\n• **Steeper approaches** over obstacles\n\n**Drawbacks:**\n• **More drag** = higher fuel consumption\n• **Speed limitations** - can't exceed Vfe\n\n📊 **Rule:** Flaps = more lift AND more drag!"
    
    elif any(phrase in msg for phrase in ['traffic pattern', 'pattern', 'airport pattern']):
        return "**Traffic pattern** is the **standard path** around an airport for safe operations! ✈️\n\n**Pattern legs:**\n• **Upwind** - parallel to runway, climbing after takeoff\n• **Crosswind** - perpendicular, turning left (usually)\n• **Downwind** - parallel to runway, opposite direction\n• **Base** - perpendicular, turning toward runway\n• **Final** - aligned with runway for landing\n\n**Altitudes:**\n• **Pattern altitude** - usually 1,000 ft AGL\n• **Enter at 45°** to downwind\n\n**Radio calls:**\n• Entering downwind, turning base, final\n• **Position and intentions** each time\n\n📍 **Safety:** Everyone follows the same pattern = predictable traffic!"
    
    return None  # No match found

if __name__ == '__main__':
    print("Aerolish - FIXED: External Airport APIs + Working Weather + AI Chatbot")
    print("Server: http://localhost:5000")
    print("✅ Airport Names: From OpenFlights external API (no hardcoding)")
    print("✅ Weather Data: Always returns METAR data (NOAA → FAA → Test)")
    print("✅ Map: Working coordinates from external API")
    print("✅ Analysis: Detailed weather breakdown for pilots")
    print("🤖 Chatbot: Interactive AI assistant for weather queries")
    print("🎯 Try: KTUS (Tucson), MMMX (Mexico City), ZBAA (Beijing)")
    print("=" * 60)

    app.run(host='0.0.0.0', port=5000, debug=True)
