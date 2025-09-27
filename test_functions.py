#!/usr/bin/env python3
from app import get_taf_data, get_pirep_data, get_sigmet_data, get_airmet_data, get_notam_data

print('=== TESTING AVIATION DATA FUNCTIONS DIRECTLY ===')
print()

# Test TAF
print('1. Testing TAF for KJFK:')
taf = get_taf_data('KJFK')
print(f'Result: {"Found" if taf else "Not found"}')
if taf:
    print(f'Data: {taf[:100]}...')
print()

# Test PIREPs  
print('2. Testing PIREPs for KJFK:')
pireps = get_pirep_data('KJFK')
print(f'Result: {len(pireps)} reports found')
if pireps:
    print(f'Sample: {pireps[0][:100]}...')
print()

# Test SIGMETs
print('3. Testing SIGMETs:')
sigmets = get_sigmet_data()
print(f'Result: {len(sigmets)} warnings found')
if sigmets:
    print(f'Sample: {sigmets[0][:100]}...')
print()

# Test AIRMETs
print('4. Testing AIRMETs:')
airmets = get_airmet_data() 
print(f'Result: {len(airmets)} advisories found')
if airmets:
    print(f'Sample: {airmets[0]["text"][:100]}...')
print()

# Test NOTAMs
print('5. Testing NOTAMs for KJFK:')
notams = get_notam_data('KJFK')
print(f'Result: {len(notams)} notices found')
if notams:
    print(f'Sample: {notams[0]["text"][:100]}...')
print()

print('=== SUMMARY ===')
data_sources = [
    ('TAF', bool(taf)),
    ('PIREPs', len(pireps) > 0),
    ('SIGMETs', len(sigmets) > 0),
    ('AIRMETs', len(airmets) > 0),
    ('NOTAMs', len(notams) > 0)
]

for name, available in data_sources:
    status = "✅ AVAILABLE" if available else "❌ NO DATA"
    print(f'{name:<8}: {status}')