# Home-bot 🤖

A local Telegram bot that acts as your personal ops assistant, running fully locally with Docker.

## Features

- 🔐 **Secure Authentication**: Single authorized user ID, silently ignores unauthorized users
- ⏰ **Reminders & Scheduling**: Set one-time reminders and recurring cron jobs using APScheduler
- 📁 **Sandboxed File Manager**: List, read, upload, and delete files in a secure directory
- 🧠 **Local LLM Integration**: Chat with a local LLM via Ollama HTTP API
- 🐳 **Fully Containerized**: Docker deployment with host networking for Ollama access
- 🚀 **Telegram as UI**: Control everything through Telegram messages

## Prerequisites

- Docker and Docker Compose
- A Telegram Bot Token from [@BotFather](https://t.me/botfather)
- Your Telegram User ID (get it from [@userinfobot](https://t.me/userinfobot))
- [Ollama](https://ollama.ai/) installed and running on your host machine

## Quick Start

### 1. Set up Ollama (on host machine)

```bash
# Install Ollama (if not already installed)
curl -fsSL https://ollama.ai/install.sh | sh

# Pull a model (e.g., llama2)
ollama pull llama2

# Verify Ollama is running
curl http://localhost:11434/api/tags
```

### 2. Configure the Bot

```bash
# Clone the repository
git clone https://github.com/kirogi97/Home-bot.git
cd Home-bot

# Create .env file from example
cp .env.example .env

# Edit .env with your configuration
nano .env
```

Required `.env` settings:
```env
TELEGRAM_BOT_TOKEN=your_bot_token_from_botfather
ALLOWED_USER_ID=your_telegram_user_id
OLLAMA_API_URL=http://localhost:11434
OLLAMA_MODEL=llama2
```

### 3. Start the Bot

```bash
# Build and start with Docker Compose
docker-compose up -d

# View logs
docker-compose logs -f

# Stop the bot
docker-compose down
```

## Usage

Once the bot is running, open Telegram and start a conversation with your bot.

### Available Commands

#### General
- `/start` - Show welcome message and command list
- `/help` - Show help message
- `/status` - Check bot status and connections

#### Reminders & Scheduling
- `/remind <minutes> <message>` - Set a one-time reminder
  - Example: `/remind 30 Take a break`
- `/schedule <cron> <message>` - Schedule a recurring task with cron syntax
  - Example: `/schedule "0 9 * * *" Good morning!`
  - Cron format: `minute hour day month day_of_week`
- `/list_jobs` - List all scheduled jobs
- `/cancel_job <job_id>` - Cancel a scheduled job

#### File Manager
- `/list_files` - List all files in your sandboxed directory
- `/read_file <filename>` - Read and display file content (first 4KB)
- Send any file as a document to upload it
- `/delete_file <filename>` - Delete a file

#### LLM Assistant
- `/ask <question>` - Ask the local LLM a question
  - Example: `/ask What is the capital of France?`
- `/chat <message>` - Chat with the LLM
  - Example: `/chat Tell me a joke`

## Security Features

- **User Authentication**: Only the specified `ALLOWED_USER_ID` can use the bot. All other users are silently ignored.
- **Sandboxed File System**: Files are stored in a dedicated directory with filename sanitization to prevent directory traversal attacks.
- **Local Only**: The LLM runs entirely on your machine. No data is sent to external services (except Telegram API for bot communication).
- **File Size Limits**: Configurable maximum file upload size (default: 10MB).

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `TELEGRAM_BOT_TOKEN` | Your Telegram bot token | Required |
| `ALLOWED_USER_ID` | Your Telegram user ID | Required |
| `OLLAMA_API_URL` | Ollama API endpoint | `http://localhost:11434` |
| `OLLAMA_MODEL` | Ollama model to use | `llama2` |
| `FILES_DIR` | File storage directory | `/app/data/files` |
| `MAX_FILE_SIZE_MB` | Max file upload size | `10` |

## Architecture

```
┌─────────────────┐
│  Telegram User  │
└────────┬────────┘
         │ (Remote UI)
         ▼
┌─────────────────┐
│  Telegram Bot   │ (This application, in Docker)
│    Container    │
└─────┬─────┬─────┘
      │     │
      │     └──────────┐
      ▼                ▼
┌──────────┐    ┌──────────────┐
│   Files  │    │    Ollama    │
│ (Volume) │    │ (Host, Port  │
│          │    │    11434)    │
└──────────┘    └──────────────┘
```

## Development

### Running without Docker

```bash
# Install dependencies
pip install -r requirements.txt

# Create .env file
cp .env.example .env

# Edit .env with your settings
nano .env

# Run the bot
python bot.py
```

### Project Structure

```
Home-bot/
├── bot.py              # Main bot application
├── requirements.txt    # Python dependencies
├── Dockerfile         # Docker image configuration
├── docker-compose.yml # Docker Compose configuration
├── .env.example       # Example environment variables
├── .gitignore        # Git ignore rules
└── README.md         # This file
```

## Troubleshooting

### Bot doesn't respond
- Check that your `ALLOWED_USER_ID` is correct
- View logs: `docker-compose logs -f`
- Ensure the bot token is valid

### Ollama connection fails
- Verify Ollama is running: `curl http://localhost:11434/api/tags`
- Check that the container is using host networking
- Ensure the model is pulled: `ollama list`

### File operations fail
- Check that the `data` directory exists and has proper permissions
- Verify `MAX_FILE_SIZE_MB` is appropriate for your files

## License

This project is open source and available under the MIT License.

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.
