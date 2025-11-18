"""
Google Drive Authentication Helper for Streamlit
Provides OAuth2 authentication for accessing restricted Google Drive files
"""

import os
import json
import pickle
from pathlib import Path
from typing import Optional
import streamlit as st

try:
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaIoBaseDownload
    import io
except ImportError:
    st.error("Missing Google Auth libraries. Run: pip install -r requirements.txt")

# Scopes for Google Drive readonly access
SCOPES = ['https://www.googleapis.com/auth/drive.readonly']

# Where to store credentials
CREDENTIALS_DIR = Path.home() / ".tb_review_portal"
TOKEN_FILE = CREDENTIALS_DIR / "token.pickle"
CLIENT_CONFIG_FILE = CREDENTIALS_DIR / "client_secret.json"


def get_client_config_instructions():
    """Return instructions for setting up OAuth credentials"""
    return """
    ## 🔐 Google Drive Authentication Setup
    
    To download restricted files, you need to set up Google OAuth credentials:
    
    ### Step 1: Create OAuth Credentials
    
    1. Go to [Google Cloud Console](https://console.cloud.google.com/)
    2. Create a new project (or select existing)
    3. Enable **Google Drive API**:
       - Go to "APIs & Services" → "Enable APIs and Services"
       - Search for "Google Drive API"
       - Click "Enable"
    
    4. Create OAuth credentials:
       - Go to "APIs & Services" → "Credentials"
       - Click "Create Credentials" → "OAuth client ID"
       - Application type: "Desktop app"
       - Name: "TB Review Portal"
       - Click "Create"
    
    5. Download the JSON file:
       - Click the download button next to your new credential
       - Save as `client_secret.json`
    
    ### Step 2: Upload client_secret.json
    
    Upload your `client_secret.json` file below, or place it at:
    ```
    ~/.tb_review_portal/client_secret.json
    ```
    
    ### Step 3: Authenticate
    
    After uploading, click "🔐 Login with Google" below.
    You'll be prompted to authorize the app in your browser.
    """


def save_client_config(config_data: bytes) -> bool:
    """Save client configuration file"""
    try:
        CREDENTIALS_DIR.mkdir(parents=True, exist_ok=True)
        CLIENT_CONFIG_FILE.write_bytes(config_data)
        return True
    except Exception as e:
        st.error(f"Failed to save client config: {e}")
        return False


def has_client_config() -> bool:
    """Check if client configuration exists"""
    return CLIENT_CONFIG_FILE.exists()


def get_stored_credentials() -> Optional[Credentials]:
    """Load stored credentials if they exist and are valid"""
    if not TOKEN_FILE.exists():
        return None
    
    try:
        with open(TOKEN_FILE, 'rb') as token:
            creds = pickle.load(token)
        
        # Refresh if expired
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
            # Save refreshed credentials
            with open(TOKEN_FILE, 'wb') as token:
                pickle.dump(creds, token)
        
        return creds if creds and creds.valid else None
    except Exception as e:
        st.warning(f"Could not load stored credentials: {e}")
        return None


def authenticate_google_drive() -> Optional[Credentials]:
    """
    Authenticate with Google Drive using OAuth2.
    Returns credentials if successful.
    """
    if not has_client_config():
        st.error("❌ Client configuration not found. Please upload client_secret.json first.")
        return None
    
    try:
        # Try to load existing credentials
        creds = get_stored_credentials()
        if creds:
            return creds
        
        # Need to do OAuth flow
        flow = InstalledAppFlow.from_client_secrets_file(
            str(CLIENT_CONFIG_FILE), SCOPES
        )
        
        # This will open a browser window for authentication
        # For Streamlit, we need to use the local server method
        creds = flow.run_local_server(
            port=8080,
            prompt='consent',
            success_message='Authentication successful! You can close this window and return to the app.'
        )
        
        # Save credentials for future use
        CREDENTIALS_DIR.mkdir(parents=True, exist_ok=True)
        with open(TOKEN_FILE, 'wb') as token:
            pickle.dump(creds, token)
        
        return creds
    
    except Exception as e:
        st.error(f"❌ Authentication failed: {str(e)}")
        return None


def download_file_with_auth(file_id: str, output_path: Path, creds: Credentials) -> bool:
    """
    Download a file from Google Drive using authenticated credentials.
    """
    try:
        service = build('drive', 'v3', credentials=creds)
        
        # Get file metadata
        file_metadata = service.files().get(fileId=file_id, fields='name,size').execute()
        file_name = file_metadata.get('name', 'file')
        file_size = int(file_metadata.get('size', 0))
        
        st.info(f"📥 Downloading: {file_name} ({file_size / 1024 / 1024:.1f} MB)")
        
        # Download file
        request = service.files().get_media(fileId=file_id)
        
        with open(output_path, 'wb') as fh:
            downloader = MediaIoBaseDownload(fh, request)
            done = False
            progress_bar = st.progress(0)
            
            while not done:
                status, done = downloader.next_chunk()
                if status:
                    progress = int(status.progress() * 100)
                    progress_bar.progress(progress / 100)
        
        progress_bar.empty()
        return output_path.exists() and output_path.stat().st_size > 0
    
    except Exception as e:
        st.error(f"❌ Download failed: {str(e)}")
        return False


def is_authenticated() -> bool:
    """Check if user is authenticated"""
    creds = get_stored_credentials()
    return creds is not None and creds.valid


def logout():
    """Clear stored credentials"""
    try:
        if TOKEN_FILE.exists():
            TOKEN_FILE.unlink()
        st.success("✅ Logged out successfully")
        return True
    except Exception as e:
        st.error(f"❌ Logout failed: {e}")
        return False


def render_auth_ui():
    """
    Render authentication UI in Streamlit sidebar or main area.
    Returns True if authenticated, False otherwise.
    """
    st.markdown("### 🔐 Google Drive Authentication")
    
    # Check if already authenticated
    if is_authenticated():
        st.success("✅ Authenticated with Google Drive")
        col1, col2 = st.columns(2)
        with col1:
            st.info(f"📁 Credentials stored at:\n`{TOKEN_FILE}`")
        with col2:
            if st.button("🚪 Logout", help="Clear stored credentials"):
                logout()
                st.rerun()
        return True
    
    # Not authenticated - show setup
    st.warning("⚠️ Not authenticated. You can only access public files.")
    
    with st.expander("📖 Setup Instructions"):
        st.markdown(get_client_config_instructions())
    
    # Check if client config exists
    if not has_client_config():
        st.markdown("#### Step 1: Upload client_secret.json")
        uploaded_config = st.file_uploader(
            "Upload client_secret.json",
            type=['json'],
            help="OAuth client credentials from Google Cloud Console"
        )
        
        if uploaded_config:
            if save_client_config(uploaded_config.read()):
                st.success("✅ Client configuration saved!")
                st.rerun()
    else:
        st.success("✅ Client configuration found")
    
    # Show login button if config exists
    if has_client_config():
        st.markdown("#### Step 2: Authenticate")
        if st.button("🔐 Login with Google", type="primary"):
            with st.spinner("Opening browser for authentication..."):
                creds = authenticate_google_drive()
                if creds:
                    st.success("✅ Authentication successful!")
                    st.balloons()
                    st.rerun()
    
    return False

