import argparse
import requests
import dns.resolver

# --- Configuration ---
# These should match the settings in your servers.
API_URL = "http://127.0.0.1:8000/send"
API_KEY = "your-secret-api-key"
DNS_SERVER = "127.0.0.1"
DNS_PORT = 5053
TARGET_DOMAIN = "chat.dns.local"

def send_message(sender, recipient, content):
    """Sends a message via the API server."""
    headers = {
        "Content-Type": "application/json",
        "X-API-Key": API_KEY
    }
    payload = {
        "sender": sender,
        "recipient": recipient,
        "content": content
    }
    try:
        response = requests.post(API_URL, json=payload, headers=headers)
        if response.status_code == 200:
            print("Message sent successfully!")
        else:
            print(f"Error: Failed to send message. Server responded with status {response.status_code}")
            print(f"Details: {response.text}")
    except requests.exceptions.RequestException as e:
        print(f"Error: Could not connect to the API server at {API_URL}.")
        print(f"Please ensure the API server is running. Details: {e}")

def read_messages(recipient):
    """Reads messages for a recipient via the DNS server."""
    resolver = dns.resolver.Resolver()
    resolver.nameservers = [DNS_SERVER]
    resolver.port = DNS_PORT
    
    query_name = f"{recipient}.{TARGET_DOMAIN}"
    
    try:
        answers = resolver.resolve(query_name, 'TXT')
        print(f"--- New Messages for {recipient} ---")
        for rdata in answers:
            # Each TXT record can have multiple strings, so we join them.
            full_message = b''.join(rdata.strings).decode('utf-8')
            print(f"> {full_message}")
        print("---------------------------------")
    except dns.resolver.NXDOMAIN:
        print(f"Error: The domain '{query_name}' does not exist. Check your configuration.")
    except dns.resolver.NoAnswer:
        print(f"No new messages for '{recipient}'.")
    except dns.resolver.LifetimeTimeout:
        print(f"Error: The query timed out. Could not connect to the DNS server at {DNS_SERVER}:{DNS_PORT}.")
        print("Please ensure the DNS server is running.")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")


def main():
    """Parses command-line arguments and calls the appropriate function."""
    parser = argparse.ArgumentParser(
        description="A quirky chat client that uses DNS TXT records for messaging.",
        formatter_class=argparse.RawTextHelpFormatter
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # --- 'send' command ---
    parser_send = subparsers.add_parser(
        "send", 
        help="Send a message.",
        description="Sends a message to a recipient via the API server."
    )
    parser_send.add_argument("-s", "--sender", required=True, help="Your username.")
    parser_send.add_argument("-r", "--recipient", required=True, help="The recipient's username.")
    parser_send.add_argument("-m", "--message", required=True, help="The content of your message (in quotes).")

    # --- 'read' command ---
    parser_read = subparsers.add_parser(
        "read", 
        help="Read your messages.",
        description="Reads new messages for a user via the custom DNS server."
    )
    parser_read.add_argument("recipient", help="The username to check messages for.")

    args = parser.parse_args()

    if args.command == "send":
        send_message(args.sender, args.recipient, args.message)
    elif args.command == "read":
        read_messages(args.recipient)

if __name__ == "__main__":
    main()