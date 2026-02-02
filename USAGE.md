# Usage Examples

This document provides practical examples of using the Home Bot.

## Getting Your Bot Token and User ID

### Get Bot Token
1. Open Telegram and search for `@BotFather`
2. Send `/newbot` command
3. Follow the instructions to create your bot
4. Copy the token provided

### Get Your User ID
1. Open Telegram and search for `@userinfobot`
2. Start the bot
3. Copy your user ID number

## Example Commands

### Reminders

```
/remind 5 Check the oven
```
Sets a reminder for 5 minutes from now.

```
/remind 60 Lunch break
```
Sets a reminder for 1 hour from now.

### Scheduled Tasks (Cron)

```
/schedule "0 9 * * *" Good morning! Time to start the day
```
Sends a message every day at 9:00 AM.

```
/schedule "0 12 * * 1-5" Lunch time! (weekdays only)
```
Sends a message at noon on weekdays.

```
/schedule "0 20 * * 6,0" Movie night reminder
```
Sends a message at 8:00 PM on weekends.

### Cron Expression Format
```
* * * * *
│ │ │ │ │
│ │ │ │ └─── Day of week (0-6, Sunday=0)
│ │ │ └───── Month (1-12)
│ │ └─────── Day of month (1-31)
│ └───────── Hour (0-23)
└─────────── Minute (0-59)
```

Common patterns:
- `*/5 * * * *` - Every 5 minutes
- `0 * * * *` - Every hour
- `0 0 * * *` - Daily at midnight
- `0 0 * * 0` - Weekly on Sunday
- `0 0 1 * *` - Monthly on the 1st

### File Management

Upload a file by sending it as a document (not as a photo).

```
/list_files
```
Shows all uploaded files.

```
/read_file notes.txt
```
Displays the content of notes.txt (first 4KB).

```
/delete_file old_notes.txt
```
Deletes the specified file.

### LLM Assistant

```
/ask What is the capital of France?
```
Gets a one-time answer from the LLM.

```
/chat Explain quantum computing in simple terms
```
Has a conversation with the LLM.

```
/ask Write a Python function to calculate fibonacci numbers
```
Get code examples from the LLM.

### Job Management

```
/list_jobs
```
Shows all scheduled recurring tasks.

```
/cancel_job cron_123456_1234567890.123
```
Cancels a specific scheduled job (use the ID from /list_jobs).

### Status Check

```
/status
```
Shows:
- Authorized user ID
- Ollama connection status
- Number of files stored
- Number of scheduled jobs

## Security Notes

- Only the configured user ID can use the bot
- All other users are silently ignored (no error message)
- Files are stored in a sandboxed directory
- Filenames are sanitized to prevent directory traversal
- File size limits prevent disk space abuse

## Tips

1. **Keep your .env secure**: Never commit your .env file with real credentials
2. **Regular backups**: Back up your data/ directory periodically
3. **Monitor resources**: Check Docker logs if the bot behaves unexpectedly
4. **Test Ollama**: Make sure Ollama is running before asking LLM questions
5. **Cron syntax**: Use online cron calculators if you're unsure about the syntax

## Troubleshooting

### Bot doesn't respond to me
- Check your `ALLOWED_USER_ID` in the .env file
- Make sure it matches your actual Telegram user ID

### LLM questions fail
- Verify Ollama is running: `curl http://localhost:11434/api/tags`
- Check the model name in .env matches a pulled model: `ollama list`
- Pull the model if needed: `ollama pull llama2`

### Files not uploading
- Make sure you're sending files as documents, not photos
- Check file size is under the configured limit (default 10MB)
- Verify the data/ directory has write permissions

### Scheduled jobs not working
- Check bot logs for errors: `docker-compose logs -f`
- Verify cron syntax with an online validator
- Make sure the bot stays running (don't stop the container)
