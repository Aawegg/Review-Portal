"""
Simple Google Authentication for Streamlit
Uses browser cookies - no OAuth setup required!
"""

import streamlit as st
from pathlib import Path
import http.cookiejar

def show_google_login_ui():
    """
    Show a simple Google login UI that uses browser cookies
    """
    st.markdown("### 🔐 Google Account Access")
    
    st.info("""
    **How this works:**
    1. Make sure you're logged into Google Drive in your browser with your work account
    2. Click the button below to extract cookies from your browser
    3. The portal will use those cookies to access Drive files
    """)
    
    # Check if cookies already exist
    cookie_file = Path.home() / '.cache' / 'gdown' / 'cookies.txt'
    
    if cookie_file.exists():
        st.success("✅ You're authenticated! The portal can access your Drive files.")
        
        col1, col2 = st.columns(2)
        with col1:
            if st.button("🔄 Refresh Authentication"):
                cookie_file.unlink()
                st.rerun()
        with col2:
            if st.button("🚪 Logout"):
                cookie_file.unlink()
                st.success("Logged out successfully")
                st.rerun()
        
        return True
    else:
        st.warning("⚠️ Not authenticated. You can only access public files.")
        
        st.markdown("""
        **Before clicking the button below:**
        1. Open a new tab and go to [drive.google.com](https://drive.google.com)
        2. Make sure you're logged in with your **work account**
        3. Come back here and click the button below
        """)
        
        if st.button("🔐 Connect Google Account", type="primary"):
            with st.spinner("Extracting authentication from browser..."):
                success, message = extract_browser_cookies()
                
                if success:
                    st.success(message)
                    st.balloons()
                    st.rerun()
                else:
                    st.error(message)
        
        return False

def extract_browser_cookies():
    """
    Extract Google cookies from the user's browser
    Returns: (success: bool, message: str)
    """
    try:
        import browser_cookie3
        
        # Try different browsers
        cj = None
        browser_used = None
        errors = []
        
        for browser_name, browser_func in [
            ('Arc', browser_cookie3.chromium),  # Arc uses Chromium base
            ('Chrome', browser_cookie3.chrome),
            ('Chromium', browser_cookie3.chromium),  # Fallback for Chromium-based browsers
            ('Firefox', browser_cookie3.firefox),
            ('Edge', browser_cookie3.edge),
            ('Safari', browser_cookie3.safari),
        ]:
            try:
                cj = browser_func(domain_name='.google.com')
                if cj and len(list(cj)) > 0:  # Make sure we got cookies
                    browser_used = browser_name
                    break
            except Exception as e:
                errors.append(f"{browser_name}: {str(e)}")
                continue
        
        if not cj or len(list(cj)) == 0:
            error_details = "\n".join(errors[:3])  # Show first 3 errors
            return False, f"""❌ Could not extract cookies from any browser.
            
**Tried browsers:** Arc, Chrome, Chromium, Firefox, Edge, Safari

**For Arc Browser users:**
Arc uses Chromium but stores cookies differently. Try this:

1. **Option 1: Use Chrome temporarily**
   - Open Google Drive in Chrome (not Arc)
   - Log in with your work account
   - Come back here and try again

2. **Option 2: Make the file public**
   - Go to Google Drive
   - Right-click your file → Share
   - Change to "Anyone with the link can view"
   - Then you won't need authentication

3. **Option 3: Export cookies manually**
   - Install "Get cookies.txt LOCALLY" Chrome extension
   - Export Google cookies
   - Save to: ~/.cache/gdown/cookies.txt

Recent errors:
{error_details}
"""
        
        # Save cookies
        cache_dir = Path.home() / '.cache' / 'gdown'
        cache_dir.mkdir(parents=True, exist_ok=True)
        cookie_file = cache_dir / 'cookies.txt'
        
        with open(cookie_file, 'w') as f:
            f.write("# Netscape HTTP Cookie File\n")
            f.write("# This is a generated file! Do not edit.\n\n")
            
            cookie_count = 0
            for cookie in cj:
                if '.google.com' in cookie.domain:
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
                    cookie_count += 1
        
        if cookie_count == 0:
            return False, "❌ No Google cookies found. Make sure you're logged into Google Drive in your browser."
        
        return True, f"✅ Successfully authenticated using {browser_used}! Found {cookie_count} cookies."
    
    except ImportError:
        return False, """
        ❌ Missing required package. Install it with:
        ```bash
        pip install browser-cookie3
        ```
        Then restart the portal.
        """
    except Exception as e:
        return False, f"❌ Authentication failed: {str(e)}"

def is_google_authenticated():
    """Check if Google authentication exists"""
    cookie_file = Path.home() / '.cache' / 'gdown' / 'cookies.txt'
    return cookie_file.exists()

