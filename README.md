# Auto Disconnect Discord Bot (Voice Channel Disconnect Bot Timer)

Voice channel management bot for discord

This Discord bot allows you to disconnect users from voice channels after a specified amount of time.

## Installation

1. Clone the repository:

2. Navigate to the project directory:

3. Install the required dependencies:

```bash

pip install -r requirements.txt

```

4. Rename the `.example.env` file to `.env`

5. Open the `.env` file and add your Discord bot token. [Find your bot token here](https://docs.discordbotstudio.org/setting-up-dbs/finding-your-bot-token).

6. Run the bot:

```bash

python main.py

```

Make sure you have Python and pip installed before proceeding with the installation.

## Usage

The bot uses the following commands:

- `!disconnect` or `!d @user [time]`: Disconnects the mentioned user from the voice channel after a specified time. The time can be in seconds (s), minutes (m), or hours (h). <br><br>
If you want to remove all user kindly use argument `all`. Example: `!disconnect all 10m`

- `!cancel` or `!c @user`: Cancels the disconnect command for the mentioned user.

- `!queue` or `!q`: Displays the current queue of disconnect commands.


## Disclaimer

Please use this bot responsibly and ensure that you have the necessary permissions to disconnect users from voice channels. Remember to comply with Discord's [Terms of Service](https://discord.com/terms) and [Developer Terms](https://discord.com/developers/docs/legal). The bot developer is not responsible for any misuse or violations.

