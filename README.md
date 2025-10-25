# LCD Display API Service

A FastAPI-based service for controlling a 16x2 LCD display (LCD1602) connected to a Raspberry Pi via I2C. The service provides a REST API for displaying messages with queueing support and automatic scrolling for long messages.

## Features

- REST API for LCD control
- Message queueing system
- Automatic text scrolling for messages longer than 16 characters
- Async operation - non-blocking API calls
- Docker support
- Detailed logging with queue statistics
- Clean shutdown handling

## Hardware Requirements

- Raspberry Pi (tested on Pi 5)
- LCD1602 display with I2C backpack (default address: 0x3F)
- I2C enabled on the Raspberry Pi

## Software Requirements

- Python 3.11 or higher
- FastAPI
- uvicorn
- smbus2
- Docker (optional)

## Local Installation

1. Enable I2C on your Raspberry Pi:
```bash
sudo raspi-config
# Navigate to Interface Options -> I2C -> Enable
```

2. Install system dependencies:
```bash
sudo apt-get update
sudo apt-get install -y python3-pip i2c-tools
```

3. Create and activate a virtual environment, then install Python dependencies:
```bash
# Create a virtual environment
python3 -m venv venv

# Activate the virtual environment
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# To deactivate the virtual environment when done
# deactivate
```

4. Run the service:
```bash
python3 lcd_api.py
```

## Docker Installation

1. Build the Docker image:
```bash
docker build -t lcd-api .
```

2. Run with Docker:
```bash
docker run --device=/dev/i2c-1 -p 7777:8000 lcd-api
```

Or using docker-compose:
```bash
docker-compose up -d
```

## API Usage

### Display a Message

```bash
curl -X POST "http://localhost:7777/display" \
     -H "Content-Type: application/json" \
     -d '{
       "line1": "Hello World",
       "line2": "From API!",
       "duration": 5.0
     }'
```

Parameters:
- `line1`: Text for the first line (required)
- `line2`: Text for the second line (optional)
- `duration`: How long to show the message in seconds (default: 5.0)

Response:
```json
{
    "status": "queued",
    "message_id": 1,
    "position_in_queue": 1,
    "queued_at": "2025-10-25T10:30:15.123456"
}
```

### Clear the Display

```bash
curl -X GET "http://localhost:7777/clear"
```

## Scrolling Behavior

- Messages longer than 16 characters automatically scroll
- 0.5-second delay between scroll positions
- 4-space padding between message repetitions
- Independent scrolling for each line
- Scrolling continues until the message duration expires

## Development

The project structure:
```
.
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── lcd_api.py
└── lcd1602.py
```

- `lcd1602.py`: LCD hardware interface module
- `lcd_api.py`: FastAPI service and queue management
- `Dockerfile` and `docker-compose.yml`: Container configuration

## Logging

The service logs detailed information about each request:
```
2025-10-25 10:30:15,123 - INFO - {"msg_type":"display_request","message":{"line1":"Hello World","line2":"From API!","duration":5.0},"queue_stats":{"queue_size":2,"active_msgs":3,"total_processed":10}}
```

## License

MIT License
