# Arc Browser Workaround

Arc browser stores cookies differently than standard Chrome, so automatic cookie extraction might not work.

## ✅ EASIEST SOLUTIONS (Pick one):

### Option 1: Use Chrome Temporarily (Recommended)
1. Open Google Chrome (not Arc)
2. Go to https://drive.google.com
3. Log in with your **work account**
4. Go back to the portal
5. Click "🔐 Connect Google Account"
6. ✅ Should work now!

**Why this works:** Chrome stores cookies in the standard location that `browser-cookie3` can read.

---

### Option 2: Make Files Public (No Auth Needed)
1. Go to Google Drive
2. Find your file
3. Right-click → **Share**
4. Change to **"Anyone with the link can view"**
5. Now you can download without authentication!

---

### Option 3: Manual Cookie Export (Advanced)

If you MUST use Arc and can't make files public:

**Step 1: Install Cookie Extension**
- Open Chrome Web Store in Arc
- Search for "Get cookies.txt LOCALLY"
- Install the extension

**Step 2: Export Cookies**
1. Go to https://drive.google.com in Arc (logged in with work account)
2. Click the extension icon
3. Click "Export" → Choose **Netscape format**
4. Save the file

**Step 3: Move to Portal Directory**
```bash
# Create cache directory
mkdir -p ~/.cache/gdown

# Move the downloaded cookies.txt file
mv ~/Downloads/drive.google.com_cookies.txt ~/.cache/gdown/cookies.txt
```

**Step 4: Test**
- Restart the portal
- Try downloading your file
- Should see "🔐 Using authenticated download"

---

## Why Arc Doesn't Work Automatically

Arc Browser is based on Chromium but:
- Stores cookies in a different location
- Uses different encryption for cookie storage
- May use different profile naming

The `browser-cookie3` library expects standard Chrome/Chromium paths.

---

## Quick Test

Run this in terminal to see if your Arc cookies are accessible:

```bash
python3 -c "
import browser_cookie3
try:
    cj = browser_cookie3.chromium(domain_name='.google.com')
    cookies = list(cj)
    print(f'✅ Found {len(cookies)} cookies')
except Exception as e:
    print(f'❌ Failed: {e}')
"
```

If it fails, use Option 1 (Chrome) or Option 2 (make public).

