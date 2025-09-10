# Policy Navigator Bot 🏛️

A Multi-Agent RAG System for Government Regulation Search powered by AIxplain and Discord

## 📋 Overview

Policy Navigator Bot is an intelligent Discord bot that enables users to query and extract insights from complex government regulations and compliance policies. Built using AIxplain's multi-agent architecture, it combines vector search capabilities with real-time policy retrieval from government APIs.

### Key Features

- **Multi-Agent RAG System**: Leverages AIxplain's team agents for intelligent document retrieval
- **Dual Storage**: Uses both Qdrant vector database and AIxplain's knowledge index
- **Discord Integration**: Full Discord slash command interface for easy interaction
- **Document Processing**: Supports PDF, DOCX, and TXT file uploads
- **Federal Register API**: Real-time policy status checking
- **Semantic Search**: Vector-based document search for accurate results
- **Session Management**: Maintains conversation context across queries

### Recording:

Link: https://drive.google.com/file/d/1cCuthhr0XoEfZu0Ji0EErCFxSLvmG6KA/view?usp=sharing

## 🏗️ Architecture

```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────┐
│                 │     │                  │     │                 │
│  Discord Bot    │────▶│  AIxplain Team   │────▶│ Federal Register│
│   Interface     │     │     Agents       │     │      API        │
│                 │     │                  │     │                 │
└─────────────────┘     └──────────────────┘     └─────────────────┘
         │                       │
         ▼                       ▼
┌─────────────────┐     ┌──────────────────┐
│                 │     │                  │
│  Qdrant Vector  │     │ AIxplain Index   │
│    Database     │     │   Repository     │
│                 │     │                  │
└─────────────────┘     └──────────────────┘
```

```
policy-navigator-bot/
│
├── aixplain/
│   ├── agents/
│        ├── knowledgeAssistant.ipynb
│        ├── policyNavigatorAgent.ipynb
│
│   ├── teamAgent/
│        ├── RegulationTeam.ipynb
│
│   ├── utilities/
│        ├── PDFTextExtractor.ipynb
│        ├── PdfUrlExtractor.ipynb
│
├── bot/
│   ├── __init__.py
│   ├── main.py                 # Discord bot entry point
│   ├── aixplain_integration.py 
│   ├── commands.py             # Bot command handlers
│   ├── policy_commands.py
│
├── ingestion/
│   ├── __init__.py
│   ├── document_processor.py  # Process uploaded documents
│
├── database/
│   ├── __init__.py
│   ├── qdrant_manager.py      # Qdrant vector DB operations
│   └── embeddings.py       
│
├── tools/
│   ├── __init__.py
│   └── federal_register.py     # Federal Register API wrapper
│
├── config/
│   ├── __init__.py
│   ├── settings.py            # Configuration management
│
│
├── data/
│   ├── uploads/               # Temporary storage for uploaded docs
│   └── cache/                 # Cache for processed documents
│   └── processed/             # For processed documents
│
├── .env.example               # Environment variables template
├── .gitignore
├── requirements.txt
├── README.md
└── run.py                     # Application entry point
```

### AIxplain Agents

1. **Knowledge Assistant**: Searches the Team Knowledge Repository for existing policy information
2. **Policy Navigator Agent**: Fetches new policy documents from Federal Register API
3. **Team Agent**: Orchestrates between agents for comprehensive responses

## 🚀 Setup Instructions

### Prerequisites

- Python 3.8+
- Discord Bot Token
- AIxplain API Key
- Qdrant Cloud instance (optional, can use local)

### 1. Clone the Repository

```bash
git clone https://github.com/yourusername/policy-navigator-bot.git
cd policy-navigator-bot
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Environment Configuration

Create a `.env` file in the root directory:

```env
# Discord Configuration
DISCORD_BOT_TOKEN=your_discord_bot_token_here

# AIxplain Configuration
AIXPLAIN_API_KEY=your_aixplain_api_key
TEAM_AGENT_ID=your_team_agent_id
KNOWLEDGE_INDEX_ID=your_knowledge_index_id
AIXPLAIN_BASE_URL=https://platform-api.aixplain.com/api/v2

# Qdrant Configuration (Optional - for local vector search)
QDRANT_URL=your_qdrant_url  # Use 'localhost' for local instance
QDRANT_API_KEY=your_qdrant_api_key  # Leave empty for local
QDRANT_COLLECTION=policy_documents
```

### 4. AIxplain Setup

1. Create an account at [AIxplain Platform](https://platform.aixplain.com)
2. Deploy the agents using the provided notebooks:
   - Create both utility tools (PDFTextExtractor, PdfUrlExtractor)
   - Create Knowledge Repository Index
   - Deploy Knowledge Assistant Agent
   - Deploy Policy Navigator Agent
   - Create and deploy Team Agent
3. Copy the deployed IDs to your `.env` file

### 5. Discord Bot Setup

1. Go to [Discord Developer Portal](https://discord.com/developers/applications)
2. Create a new application
3. Go to Bot section and create a bot
4. Copy the bot token to your `.env` file
5. Enable necessary intents (message content, guild messages)
6. Generate invite link with bot and application.commands scopes
7. Add bot to your Discord server

### 6. Run the Bot

```bash
python run.py
```

## 📊 Data Sources

### Integrated APIs
- **Federal Register API**: Real-time access to U.S. government regulations
  - Endpoint: `https://www.federalregister.gov/api/v1`
  - Documentation: [Federal Register API Docs](https://www.federalregister.gov/developers/api/v1)

### Sample Datasets
- Government policy documents from [Data.gov](https://www.data.gov)
- EPA regulations from [EPA Website](https://www.epa.gov)

### Supported Document Formats
- PDF (government reports, policy documents)
- DOCX (office documents, memos)
- TXT (plain text regulations)

## 🛠️ Tool Integration

### 1. Qdrant Vector Database
```python
# Automatic setup on first run
# Stores document embeddings for semantic search
# Uses all-MiniLM-L6-v2 for embeddings (384 dimensions)
```

### 2. AIxplain Integration
```python
# Team Agent orchestrates between:
# - Knowledge Assistant (index search)
# - Policy Navigator (external API calls)
# Maintains session context for follow-up questions
```

### 3. Federal Register API
```python
# Direct integration for policy status checks
# Retrieves document metadata and PDFs
# Real-time updates on regulation changes
```

## 💬 Example Usage

### Discord Commands

#### Upload a Document
```
/upload [attach PDF]
Description: "EPA Clean Air Act regulations"
```
**Response:**
```
✅ Document Uploaded Successfully
Filename: epa_clean_air_act.pdf
Document ID: abc123def456
Chunks Created: 45
Vectors Indexed: 45
```

#### Query Documents
```
/ask "What are the compliance requirements for small businesses under the Clean Air Act?"
```
**Response:**
```
📋 Policy Assistant Response

Based on the Clean Air Act regulations in the repository:

Small businesses (defined as having fewer than 100 employees) have the following compliance requirements:

1. **Emission Standards**: Must comply with National Ambient Air Quality Standards (NAAQS)
2. **Reporting**: Quarterly emissions reporting required for facilities exceeding threshold
3. **Permits**: Title V permit required for major sources
4. **Exemptions**: Small business exemption available for sources emitting less than 10 tons/year

[Source: EPA Clean Air Act, Section 507, Document ID: abc123def456]
```

#### Check Policy Status
```
/check_policy 2025-17124
```
**Response:**
```
📜 Policy Status: 2025-17124

Title: Notice of Issuance of Final Determination Concerning Neat Board Pro
Status: Active
Publication Date: 2025-09-08
Agency: U.S. Customs and Border Protection

Summary: Final determination issued regarding country of origin for Neat Board Pro. 
Determination concludes last substantial transformation occurs in Taiwan.

Effective Date: August 27, 2025
Review Deadline: October 8, 2025
```

#### Search Documents
```
/search "environmental impact assessment"
```
**Response:**
```
🔍 Search Results for: environmental impact assessment

1. 🟢 EPA_Guidelines_2025.pdf (92% match)
• "Environmental impact assessments must include baseline studies..."

2. 🟡 NEPA_Requirements.pdf (78% match)
• "All federal projects require comprehensive environmental impact..."

3. 🟡 State_Regulations.pdf (65% match)
• "State-level environmental assessments follow federal guidelines..."
```

## 🔮 Future Improvements

### Enhanced Agent Capabilities
- **Summarization Agent**: Automatic document summarization for quick insights
- **Translation Agent**: Multi-language support for international regulations
- **Compliance Checker**: Automated compliance verification against regulations

### UI/UX Enhancements
- **Voice Integration**: Alexa/Google Assistant support

### Data Integration
- **Court Listener API**: Integration with case law database
- **State Regulations**: Expand to state-level policy databases

### Technical Improvements
- **Caching Layer**: Redis caching for frequently accessed documents
- **Batch Processing**: Bulk document upload and processing
- **Multi-tenant Support**: Separate workspaces for different organizations

### Advanced Features
- **Export Functionality**: Generate reports in various formats
- **Audit Trail**: Complete logging of all queries and actions

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## 🙏 Acknowledgments

- [AIxplain](https://aixplain.com) for the multi-agent platform
- [Discord.py](https://discordpy.readthedocs.io/) for the bot framework
- [Qdrant](https://qdrant.tech/) for vector database
- [Federal Register](https://www.federalregister.gov/) for API access
- [LangChain](https://langchain.com/) for text processing utilities

## 📧 Contact

For questions or support, please reach out:
- Email: abdullahsemrin@gmail.com

---
