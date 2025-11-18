import browser_cookie3
from pathlib import Path
import http.cookiejar

# Get cookies from your browser (change to firefox() if you use Firefox)
print("📥 Extracting cookies from Chrome...")
try:
    cj = browser_cookie3.chrome(domain_name='.google.com')
except:
    print("❌ Chrome failed, trying Firefox...")
    try:
        cj = browser_cookie3.firefox(domain_name='.google.com')
    except:
        print("❌ Firefox failed, trying Edge...")
        cj = browser_cookie3.edge(domain_name='.google.com')

# Create gdown cache directory
cache_dir = Path.home() / '.cache' / 'gdown'
cache_dir.mkdir(parents=True, exist_ok=True)

# Save cookies in Netscape format (text file)
cookie_file = cache_dir / 'cookies.txt'

print(f"💾 Saving cookies to: {cookie_file}")

with open(cookie_file, 'w') as f:
    f.write("# Netscape HTTP Cookie File\n")
    f.write("# This is a generated file! Do not edit.\n\n")
    
    for cookie in cj:
        if '.google.com' in cookie.domain:
            # Netscape cookie format
            line = '\t'.join([
                cookie.domain,
                'TRUE' if cookie.domain.startswith('.') else 'FALSE',
                cookie.path,
                'TRUE' if cookie.secure else 'FALSE',
                str(cookie.expires) if cookie.expires else '0',
                cookie.name,
                cookie.value
            ])
            f.write(line + '\n')

print("✅ Cookies saved successfully!")
print("✅ gdown will now use your work account!")
print(f"\n📂 Cookie file location: {cookie_file}")
print("\nNow try downloading:")
print("  gdown 1Usw4NACCOk1iFOGcYvM8o6eH5MbAHes0 -O test.zip")
