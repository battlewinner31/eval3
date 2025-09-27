#!/usr/bin/env python3
"""
Test script to verify real-time aviation data fetching
"""

import requests
import json
from datetime import datetime

# Test aviation data fetching functions
def test_taf_data():
    """Test TAF data fetching"""
    print("🔍 Testing TAF data for KJFK...")
    try:
        url = "https://aviationweather.gov/api/data/taf?format=json&ids=KJFK"
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            data = response.json()
            if data and len(data) > 0:
                taf_text = data[0].get('raw_text', '')
                print(f"✅ TAF Success: {taf_text[:100]}...")
                return True
            else:
                print("❌ No TAF data found")
    except Exception as e:
        print(f"❌ TAF Error: {e}")
    return False

def test_pirep_data():
    """Test PIREP data fetching"""
    print("\n🔍 Testing PIREP data for KJFK...")
    try:
        url = "https://aviationweather.gov/api/data/airrep?format=json&ids=KJFK"
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            data = response.json()
            if data and len(data) > 0:
                pirep_count = len(data)
                sample_pirep = data[0].get('raw_text', '')
                print(f"✅ PIREP Success: Found {pirep_count} reports")
                print(f"   Sample: {sample_pirep[:100]}...")
                return True
            else:
                print("❌ No PIREP data found")
    except Exception as e:
        print(f"❌ PIREP Error: {e}")
    return False

def test_sigmet_data():
    """Test SIGMET data fetching"""
    print("\n🔍 Testing SIGMET data...")
    try:
        url = "https://aviationweather.gov/api/data/isigmet?format=json"
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            data = response.json()
            if data and len(data) > 0:
                sigmet_count = len(data)
                sample_sigmet = data[0].get('raw_text', '')
                print(f"✅ SIGMET Success: Found {sigmet_count} active warnings")
                print(f"   Sample: {sample_sigmet[:100]}...")
                return True
            else:
                print("❌ No active SIGMETs found")
                return True  # This is normal - no active warnings
    except Exception as e:
        print(f"❌ SIGMET Error: {e}")
    return False

def test_airmet_data():
    """Test AIRMET data fetching"""
    print("\n🔍 Testing AIRMET data...")
    try:
        url = "https://aviationweather.gov/api/data/airsigmet?format=json&type=airmet"
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            data = response.json()
            if data and len(data) > 0:
                airmet_count = len(data)
                sample_airmet = data[0].get('raw_text', '')
                print(f"✅ AIRMET Success: Found {airmet_count} active advisories")
                print(f"   Sample: {sample_airmet[:100]}...")
                return True
            else:
                print("❌ No active AIRMETs found")
                return True  # This is normal - no active warnings
    except Exception as e:
        print(f"❌ AIRMET Error: {e}")
    return False

def test_metar_data():
    """Test METAR data fetching"""
    print("\n🔍 Testing METAR data for KJFK...")
    try:
        # Test NOAA source
        url = "https://tgftp.nws.noaa.gov/data/observations/metar/stations/KJFK.TXT"
        response = requests.get(url, timeout=8)
        if response.status_code == 200:
            lines = response.text.strip().split('\n')
            if len(lines) >= 2:
                metar_line = lines[1].strip()
                print(f"✅ METAR Success (NOAA): {metar_line}")
                return True
        
        # Test FAA ADDS source
        url = "https://aviationweather.gov/api/data/metar?format=json&ids=KJFK"
        response = requests.get(url, timeout=8)
        if response.status_code == 200:
            data = response.json()
            if data and len(data) > 0:
                metar_text = data[0].get('raw_text', '')
                print(f"✅ METAR Success (FAA): {metar_text}")
                return True
    except Exception as e:
        print(f"❌ METAR Error: {e}")
    return False

if __name__ == "__main__":
    print("=" * 60)
    print("🛩️  REAL-TIME AVIATION DATA TEST")
    print("=" * 60)
    print(f"Test started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    tests = [
        ("METAR Data", test_metar_data),
        ("TAF Data", test_taf_data), 
        ("PIREP Data", test_pirep_data),
        ("SIGMET Data", test_sigmet_data),
        ("AIRMET Data", test_airmet_data)
    ]
    
    results = []
    for test_name, test_func in tests:
        print(f"\n{'='*20} {test_name} {'='*20}")
        success = test_func()
        results.append((test_name, success))
    
    print("\n" + "=" * 60)
    print("🏁 TEST SUMMARY")
    print("=" * 60)
    for test_name, success in results:
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{test_name:<15}: {status}")
    
    passed = sum(1 for _, success in results if success)
    total = len(results)
    print(f"\nOverall: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All real-time aviation data sources are working!")
    else:
        print("⚠️  Some data sources may be temporarily unavailable")
        print("   This is normal for SIGMET/AIRMET if no warnings are active")