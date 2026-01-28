"""
Wiki Page Generator - Web Application
=====================================
This app lets you:
1. Upload documents or paste text as context
2. Use AI (OpenAI) to generate well-structured content
3. Create wiki pages in Confluence automatically
"""

import os
import json
import base64
import requests
from pathlib import Path
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv, set_key, dotenv_values
from openai import OpenAI

# Path to .env file
ENV_FILE_PATH = Path(__file__).parent / '.env'

# Load environment variables from .env file
load_dotenv(ENV_FILE_PATH)

# Create the Flask app
app = Flask(__name__)

# Maximum file size: 10MB
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024


# =============================================================================
# CONFIGURATION (Reloadable)
# =============================================================================

def get_config():
    """Get current configuration, reloading from .env file."""
    # Reload .env file to get latest values
    config = dotenv_values(ENV_FILE_PATH)
    return {
        'CONFLUENCE_TOKEN': config.get('CONFLUENCE_TOKEN', ''),
        'CONFLUENCE_HOST': config.get('CONFLUENCE_HOST', 'wiki.corp.adobe.com'),
        'OPENAI_API_KEY': config.get('OPENAI_API_KEY', '')
    }


def mask_token(token: str) -> str:
    """Mask a token for display, showing first 8 and last 4 characters."""
    if not token or len(token) < 16:
        return token
    return f"{token[:8]}...{token[-4:]}"


def validate_confluence_token(token: str, host: str) -> dict:
    """Test if Confluence token is valid by making a simple API call."""
    try:
        url = f"https://{host}/rest/api/content?limit=1"
        headers = {
            'Authorization': f'Bearer {token}',
            'Content-Type': 'application/json'
        }
        response = requests.get(url, headers=headers, timeout=10)
        
        if response.status_code == 200:
            return {'valid': True}
        elif response.status_code == 401:
            return {'valid': False, 'error': 'Invalid or expired token'}
        else:
            return {'valid': False, 'error': f'API returned status {response.status_code}'}
    except requests.exceptions.Timeout:
        return {'valid': False, 'error': 'Connection timeout - check your network'}
    except Exception as e:
        return {'valid': False, 'error': str(e)}


def validate_openai_token(token: str) -> dict:
    """Test if OpenAI API key is valid by making a simple API call."""
    try:
        client = OpenAI(api_key=token)
        # Make a minimal API call to test the key
        response = client.models.list()
        return {'valid': True}
    except Exception as e:
        error_msg = str(e)
        if 'invalid_api_key' in error_msg.lower() or 'incorrect api key' in error_msg.lower():
            return {'valid': False, 'error': 'Invalid API key'}
        elif 'rate limit' in error_msg.lower():
            return {'valid': True}  # Rate limit means the key is valid
        else:
            return {'valid': False, 'error': error_msg[:100]}


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def extract_text_from_file(file):
    """
    Extract text content from uploaded files.
    Supports: .txt, .md, .pdf, .docx
    """
    filename = file.filename.lower()
    
    if filename.endswith('.txt') or filename.endswith('.md'):
        # Plain text files
        return file.read().decode('utf-8')
    
    elif filename.endswith('.pdf'):
        # PDF files
        try:
            from PyPDF2 import PdfReader
            import io
            pdf_reader = PdfReader(io.BytesIO(file.read()))
            text = ""
            for page in pdf_reader.pages:
                text += page.extract_text() + "\n"
            return text
        except Exception as e:
            return f"[Error reading PDF: {str(e)}]"
    
    elif filename.endswith('.docx'):
        # Word documents
        try:
            from docx import Document
            import io
            doc = Document(io.BytesIO(file.read()))
            text = "\n".join([para.text for para in doc.paragraphs])
            return text
        except Exception as e:
            return f"[Error reading DOCX: {str(e)}]"
    
    else:
        return f"[Unsupported file type: {filename}]"


def generate_content_with_ai(context: str, prompt: str) -> str:
    """
    Use OpenAI to generate wiki content based on context and prompt.
    """
    config = get_config()
    if not config['OPENAI_API_KEY']:
        return "Error: OpenAI API key not configured. Please click the Settings button (⚙️) to add your API key."
    
    try:
        client = OpenAI(api_key=config['OPENAI_API_KEY'])
        
        system_message = """You are an expert technical writer for Confluence wiki pages.
Your task is to create well-structured, professional wiki content.

Guidelines:
- Use clear headings and subheadings
- Include bullet points and numbered lists where appropriate
- Keep paragraphs concise and readable
- Use tables for structured data when helpful
- Write in a professional but approachable tone
- Format the output in Confluence-compatible HTML format

Use these HTML tags for formatting:
- <h1>, <h2>, <h3> for headings
- <p> for paragraphs
- <ul>, <ol>, <li> for lists
- <table>, <tr>, <th>, <td> for tables
- <strong> for bold, <em> for italic
- <code> for inline code
"""
        
        user_message = f"""Context/Source Material:
---
{context}
---

Instructions: {prompt}

Please generate well-formatted Confluence wiki content based on the above context and instructions."""
        
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": system_message},
                {"role": "user", "content": user_message}
            ],
            max_tokens=4000,
            temperature=0.7
        )
        
        return response.choices[0].message.content
        
    except Exception as e:
        return f"Error generating content: {str(e)}"


def get_confluence_headers():
    """Get headers for Confluence API requests."""
    config = get_config()
    return {
        'Authorization': f'Bearer {config["CONFLUENCE_TOKEN"]}',
        'Content-Type': 'application/json',
        'Accept': 'application/json'
    }


def parse_wiki_url(url: str) -> dict:
    """
    Parse a Confluence URL to extract space key and page info.
    Examples:
    - https://wiki.corp.adobe.com/display/GenStudio/PageName
    - https://wiki.corp.adobe.com/pages/viewpage.action?spaceKey=GenStudio&title=PageName
    """
    result = {'space_key': None, 'page_title': None, 'page_id': None}
    
    if '/display/' in url:
        # Format: /display/SPACE/PageTitle
        parts = url.split('/display/')
        if len(parts) > 1:
            path_parts = parts[1].split('/')
            result['space_key'] = path_parts[0]
            if len(path_parts) > 1:
                result['page_title'] = path_parts[1].replace('+', ' ')
    
    elif 'spaceKey=' in url:
        # Format: ?spaceKey=SPACE&title=PageTitle
        import urllib.parse
        parsed = urllib.parse.urlparse(url)
        params = urllib.parse.parse_qs(parsed.query)
        result['space_key'] = params.get('spaceKey', [None])[0]
        result['page_title'] = params.get('title', [None])[0]
        if result['page_title']:
            result['page_title'] = urllib.parse.unquote(result['page_title'])
    
    elif 'pageId=' in url:
        # Format: ?pageId=12345
        import urllib.parse
        parsed = urllib.parse.urlparse(url)
        params = urllib.parse.parse_qs(parsed.query)
        result['page_id'] = params.get('pageId', [None])[0]
    
    return result


def get_page_id_by_title(space_key: str, title: str) -> str:
    """Get page ID by space key and title."""
    import urllib.parse
    config = get_config()
    encoded_title = urllib.parse.quote(title)
    
    url = f"https://{config['CONFLUENCE_HOST']}/rest/api/content"
    params = {
        'spaceKey': space_key,
        'title': title,
        'expand': 'version'
    }
    
    response = requests.get(url, headers=get_confluence_headers(), params=params)
    
    if response.status_code == 200:
        data = response.json()
        if data.get('results'):
            return data['results'][0]['id']
    
    return None


def create_confluence_page(space_key: str, title: str, content: str, parent_id: str = None) -> dict:
    """
    Create a new page in Confluence.
    """
    config = get_config()
    if not config['CONFLUENCE_TOKEN']:
        return {'success': False, 'error': 'Confluence token not configured. Please click Settings (⚙️) to add your token.'}
    
    url = f"https://{config['CONFLUENCE_HOST']}/rest/api/content"
    
    payload = {
        'type': 'page',
        'title': title,
        'space': {'key': space_key},
        'body': {
            'storage': {
                'value': content,
                'representation': 'storage'
            }
        }
    }
    
    # Add parent page if specified
    if parent_id:
        payload['ancestors'] = [{'id': parent_id}]
    
    try:
        response = requests.post(
            url,
            headers=get_confluence_headers(),
            json=payload
        )
        
        if response.status_code == 200:
            data = response.json()
            page_url = f"https://{config['CONFLUENCE_HOST']}/pages/viewpage.action?pageId={data['id']}"
            return {
                'success': True,
                'page_id': data['id'],
                'page_url': page_url,
                'title': data['title']
            }
        else:
            return {
                'success': False,
                'error': f"API Error {response.status_code}: {response.text}"
            }
            
    except Exception as e:
        return {'success': False, 'error': str(e)}


def get_wiki_content(url: str) -> dict:
    """
    Get content from a Confluence wiki page.
    """
    config = get_config()
    if not config['CONFLUENCE_TOKEN']:
        return {'success': False, 'error': 'Confluence token not configured. Please click Settings (⚙️) to add your token.'}
    
    parsed = parse_wiki_url(url)
    
    # Get page ID
    page_id = parsed.get('page_id')
    if not page_id and parsed.get('space_key') and parsed.get('page_title'):
        page_id = get_page_id_by_title(parsed['space_key'], parsed['page_title'])
    
    if not page_id:
        return {'success': False, 'error': 'Could not find page'}
    
    api_url = f"https://{config['CONFLUENCE_HOST']}/rest/api/content/{page_id}?expand=body.storage,version"
    
    try:
        response = requests.get(api_url, headers=get_confluence_headers())
        
        if response.status_code == 200:
            data = response.json()
            return {
                'success': True,
                'title': data['title'],
                'content': data['body']['storage']['value'],
                'version': data['version']['number']
            }
        else:
            return {'success': False, 'error': f"API Error {response.status_code}"}
            
    except Exception as e:
        return {'success': False, 'error': str(e)}


def search_wiki(query: str, space_key: str = None) -> dict:
    """
    Search for wiki pages.
    """
    config = get_config()
    if not config['CONFLUENCE_TOKEN']:
        return {'success': False, 'error': 'Confluence token not configured. Please click Settings (⚙️) to add your token.'}
    
    url = f"https://{config['CONFLUENCE_HOST']}/rest/api/content/search"
    
    cql = f'text ~ "{query}"'
    if space_key:
        cql += f' AND space = "{space_key}"'
    
    params = {'cql': cql, 'limit': 20}
    
    try:
        response = requests.get(url, headers=get_confluence_headers(), params=params)
        
        if response.status_code == 200:
            data = response.json()
            results = []
            for item in data.get('results', []):
                results.append({
                    'id': item['id'],
                    'title': item['title'],
                    'url': f"https://{config['CONFLUENCE_HOST']}/pages/viewpage.action?pageId={item['id']}"
                })
            return {'success': True, 'results': results}
        else:
            return {'success': False, 'error': f"API Error {response.status_code}"}
            
    except Exception as e:
        return {'success': False, 'error': str(e)}


# =============================================================================
# WEB ROUTES (URLs that the browser can access)
# =============================================================================

@app.route('/')
def home():
    """Show the main page."""
    return render_template('index.html')


@app.route('/api/generate', methods=['POST'])
def generate():
    """
    Generate wiki content from context and prompt.
    This is called when user clicks "Generate Content" button.
    """
    try:
        # Get the prompt and manual text
        prompt = request.form.get('prompt', '')
        manual_text = request.form.get('manual_text', '')
        
        # Collect all context
        context_parts = []
        
        # Add manual text if provided
        if manual_text.strip():
            context_parts.append(f"=== Manual Input ===\n{manual_text}")
        
        # Process uploaded files
        files = request.files.getlist('files')
        for file in files:
            if file.filename:
                file_text = extract_text_from_file(file)
                context_parts.append(f"=== File: {file.filename} ===\n{file_text}")
        
        # Combine all context
        full_context = "\n\n".join(context_parts)
        
        if not full_context.strip():
            return jsonify({'success': False, 'error': 'No context provided. Please upload files or enter text.'})
        
        # Generate content with AI
        generated_content = generate_content_with_ai(full_context, prompt)
        
        return jsonify({
            'success': True,
            'content': generated_content
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/create-page', methods=['POST'])
def create_page():
    """
    Create a new wiki page with the generated content.
    """
    try:
        data = request.json
        space_key = data.get('space_key')
        title = data.get('title')
        content = data.get('content')
        parent_url = data.get('parent_url', '')
        
        if not all([space_key, title, content]):
            return jsonify({'success': False, 'error': 'Missing required fields'})
        
        # Get parent page ID if URL provided
        parent_id = None
        if parent_url:
            parsed = parse_wiki_url(parent_url)
            if parsed.get('page_id'):
                parent_id = parsed['page_id']
            elif parsed.get('space_key') and parsed.get('page_title'):
                parent_id = get_page_id_by_title(parsed['space_key'], parsed['page_title'])
        
        result = create_confluence_page(space_key, title, content, parent_id)
        return jsonify(result)
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/read-page', methods=['POST'])
def read_page():
    """
    Read content from an existing wiki page.
    """
    try:
        data = request.json
        url = data.get('url')
        
        if not url:
            return jsonify({'success': False, 'error': 'URL is required'})
        
        result = get_wiki_content(url)
        return jsonify(result)
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/search', methods=['POST'])
def search():
    """
    Search wiki pages.
    """
    try:
        data = request.json
        query = data.get('query')
        space_key = data.get('space_key')
        
        if not query:
            return jsonify({'success': False, 'error': 'Search query is required'})
        
        result = search_wiki(query, space_key)
        return jsonify(result)
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/config-status', methods=['GET'])
def config_status():
    """
    Check if the app is properly configured.
    """
    config = get_config()
    return jsonify({
        'confluence_configured': bool(config['CONFLUENCE_TOKEN']),
        'openai_configured': bool(config['OPENAI_API_KEY']),
        'confluence_host': config['CONFLUENCE_HOST']
    })


@app.route('/api/get-tokens', methods=['GET'])
def get_tokens():
    """
    Get current tokens (masked for security).
    """
    config = get_config()
    return jsonify({
        'confluence_token': bool(config['CONFLUENCE_TOKEN']),
        'confluence_token_masked': mask_token(config['CONFLUENCE_TOKEN']) if config['CONFLUENCE_TOKEN'] else '',
        'openai_token': bool(config['OPENAI_API_KEY']),
        'openai_token_masked': mask_token(config['OPENAI_API_KEY']) if config['OPENAI_API_KEY'] else '',
        'confluence_host': config['CONFLUENCE_HOST']
    })


@app.route('/api/save-tokens', methods=['POST'])
def save_tokens():
    """
    Save and validate new tokens.
    """
    try:
        data = request.json
        config = get_config()
        errors = []
        
        # Validate Confluence token if provided
        if 'confluence_token' in data:
            new_conf_token = data['confluence_token'].strip()
            if new_conf_token:
                validation = validate_confluence_token(new_conf_token, config['CONFLUENCE_HOST'])
                if validation['valid']:
                    set_key(ENV_FILE_PATH, 'CONFLUENCE_TOKEN', new_conf_token)
                else:
                    errors.append(f"Confluence: {validation['error']}")
        
        # Validate OpenAI token if provided
        if 'openai_token' in data:
            new_openai_token = data['openai_token'].strip()
            if new_openai_token:
                validation = validate_openai_token(new_openai_token)
                if validation['valid']:
                    set_key(ENV_FILE_PATH, 'OPENAI_API_KEY', new_openai_token)
                else:
                    errors.append(f"OpenAI: {validation['error']}")
        
        if errors:
            return jsonify({
                'success': False,
                'error': 'Token validation failed',
                'details': ' | '.join(errors)
            })
        
        return jsonify({'success': True, 'message': 'Tokens saved successfully'})
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


# =============================================================================
# RUN THE APP
# =============================================================================

if __name__ == '__main__':
    config = get_config()
    print("\n" + "="*60)
    print("   Wiki Page Generator")
    print("="*60)
    print(f"\n   Open your browser to: http://localhost:5000")
    print(f"\n   Confluence Host: {config['CONFLUENCE_HOST']}")
    print(f"   Confluence Token: {'Configured' if config['CONFLUENCE_TOKEN'] else 'NOT SET'}")
    print(f"   OpenAI API Key: {'Configured' if config['OPENAI_API_KEY'] else 'NOT SET'}")
    print("\n" + "="*60 + "\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000)
