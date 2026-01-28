# Wiki Page Generator

A web application that helps you create Confluence wiki pages using AI. Upload documents or paste text as context, and let OpenAI generate well-structured wiki content.

![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)
![Flask](https://img.shields.io/badge/Flask-3.0-green.svg)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)

## Features

- **Create Wiki Pages** - Generate structured wiki pages from source materials
- **Create Release Notes** - Use customizable templates for professional release notes
- **File Upload** - Drag & drop support for .txt, .md, .pdf, .docx files
- **Voice Input Support** - Compatible with Whisper Flow, Speechify, and other voice-to-text tools
- **AI-Powered** - Uses OpenAI GPT-4 for intelligent content generation
- **Direct Confluence Integration** - Creates pages directly in Adobe Confluence
- **Token Management** - Easy settings UI to configure your API tokens
- **Modern UI** - Beautiful dark-themed interface with sidebar navigation

## Screenshots

```
┌─────────────────────────────────────────────────────────────┐
│ ┌──────────────┐ ┌────────────────────────────────────────┐ │
│ │ Wiki Gen  ⚙️ │ │  Create Wiki Page                      │ │
│ │              │ │  ┌─────────────┐  ┌─────────────────┐  │ │
│ │ 📄 Create    │ │  │ Context     │  │ Generated       │  │ │
│ │    Wiki Page │ │  │ [Drop files]│  │ Content         │  │ │
│ │              │ │  │             │  │                 │  │ │
│ │ 📋 Release   │ │  │ Prompt      │  │ Wiki Dest.      │  │ │
│ │    Note      │ │  │ [________]  │  │ [Space] [Title] │  │ │
│ │              │ │  └─────────────┘  └─────────────────┘  │ │
│ │ ❓ Help      │ │                                        │ │
│ └──────────────┘ └────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
```

## Quick Start

### Prerequisites

- **Python 3.8+** installed on your machine
- **Confluence Personal Access Token** (from wiki.corp.adobe.com)
- **OpenAI API Key** (from platform.openai.com)

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/YOUR_USERNAME/wiki-generator.git
   cd wiki-generator
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the application**
   ```bash
   python app.py
   ```

4. **Open in browser**
   ```
   http://localhost:5000
   ```

5. **Configure your tokens**
   - Click the ⚙️ (Settings) icon in the sidebar
   - Add your Confluence token and OpenAI API key
   - Tokens are validated and saved locally

## Getting Your Tokens

### Confluence Personal Access Token

1. Go to [wiki.corp.adobe.com](https://wiki.corp.adobe.com)
2. Click your profile icon (top right)
3. Go to **Settings** → **Personal Access Tokens**
4. Create a new token with appropriate permissions
5. Copy the token

### OpenAI API Key

1. Go to [platform.openai.com/api-keys](https://platform.openai.com/api-keys)
2. Sign in or create an account
3. Click **"Create new secret key"**
4. Copy the key (starts with `sk-`)

## Usage

### Create Wiki Page

1. Select **"Create Wiki Page"** from the sidebar
2. **Add context**: Upload files or paste text
3. **Customize prompt**: Edit the default prompt if needed
4. Click **"Generate Content"**
5. Review the generated content
6. Enter **Space Key** and **Page Title**
7. Click **"Create Wiki Page"**

### Create Release Note

1. Select **"Create Release Note"** from the sidebar
2. **Add context**: Upload release information, JIRA tickets, etc.
3. **Edit template** (optional): Click "Edit Template" to customize
4. Click **"Generate Release Note"**
5. Review and publish to Confluence

## Project Structure

```
wiki-generator/
├── app.py              # Flask backend application
├── requirements.txt    # Python dependencies
├── .env.example        # Template for environment variables
├── .gitignore          # Git ignore rules
├── README.md           # This file
└── templates/
    └── index.html      # Frontend UI (HTML/CSS/JS)
```

## Configuration

The application uses a `.env` file for configuration. On first run, configure your tokens through the Settings UI, which will create this file automatically.

```env
# Confluence Settings
CONFLUENCE_TOKEN=your_token_here
CONFLUENCE_HOST=wiki.corp.adobe.com

# OpenAI Settings
OPENAI_API_KEY=your_api_key_here
```

## Deployment (Optional)

### Deploy to Vercel

1. Install Vercel CLI:
   ```bash
   npm i -g vercel
   ```

2. Create `vercel.json`:
   ```json
   {
     "builds": [{"src": "app.py", "use": "@vercel/python"}],
     "routes": [{"src": "/(.*)", "dest": "app.py"}]
   }
   ```

3. Deploy:
   ```bash
   vercel --prod
   ```

4. Set environment variables in Vercel dashboard

## Troubleshooting

| Issue | Solution |
|-------|----------|
| "Token not configured" | Click Settings (⚙️) and add your tokens |
| "Connection error" | Check VPN connection to Adobe network |
| "Invalid token" | Regenerate your token and try again |
| "Page creation fails" | Verify space key exists and you have permissions |
| "Slow generation" | Large documents take longer; try smaller chunks |

## Security Notes

- **Tokens are stored locally** in `.env` file (never committed to git)
- **`.env` is in `.gitignore`** - your tokens stay private
- **Tokens are validated** before saving
- **No data is sent** to external servers except OpenAI and Confluence APIs

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## License

MIT License - feel free to use this project for personal or commercial purposes.

## Author

Created for Adobe GenStudio team.

---

**Note**: This application is designed for use with Adobe's internal Confluence (wiki.corp.adobe.com). For other Confluence instances, you may need to modify the `CONFLUENCE_HOST` setting.
