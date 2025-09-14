import sqlite3
import socketserver
from dnslib import DNSRecord, DNSHeader, DNSQuestion, RR, TXT, QTYPE

DATABASE_FILE = "chat.db"
HOST = "127.0.0.1"
PORT = 5053
TARGET_DOMAIN = "chat.dns.local"

class DNSChatResolver:
    """
    Handles the logic of fetching messages from the database and preparing the DNS response.
    """

    def resolve(self, request: DNSRecord):
        reply = request.reply()
        q = request.q
        qname = q.qname
        qtype = q.qtype
        qname_str = str(qname).rstrip('.')

        # We only care about TXT queries for our specific domain.
        if qtype == QTYPE.TXT and qname_str.endswith(TARGET_DOMAIN):
            recipient = qname_str.split('.')[0]
            print(f"Received TXT query for recipient: '{recipient}'")

            messages, message_ids = self._get_messages_from_db(recipient)

            if messages:
                # We can concatenate multiple messages.
                # DNS TXT records can be split into multiple strings.
                reply.add_answer(RR(qname, qtype, rdata=TXT(messages)))
                print(f"Found {len(message_ids)} message(s). Sending in reply.")
                self._mark_messages_as_delivered(message_ids)
            else:
                reply.add_answer(RR(qname, qtype, rdata=TXT("No new messages.")))
                print("No new messages found.")
        else:
            # For any other query, we'll just return an empty success response.
            print(f"Ignoring non-TXT or non-domain query for '{qname}'.")

        return reply

    def _get_messages_from_db(self, recipient):
        """Fetches all undelivered messages for a given recipient."""
        messages = []
        message_ids = []
        try:
            conn = sqlite3.connect(DATABASE_FILE)
            cursor = conn.cursor()
            cursor.execute(
                "SELECT id, sender, content FROM messages WHERE recipient = ? AND is_delivered = 0",
                (recipient,),
            )
            rows = cursor.fetchall()
            for row in rows:
                message_ids.append(row[0])
                # Format the message for readability.
                messages.append(f"From: {row[1]} - Msg: {row[2]}")
            conn.close()
        except sqlite3.Error as e:
            print(f"Database error while fetching messages: {e}")
        return messages, message_ids

    def _mark_messages_as_delivered(self, message_ids):
        """Updates the is_delivered flag for a list of message IDs."""
        if not message_ids:
            return
        try:
            conn = sqlite3.connect(DATABASE_FILE)
            cursor = conn.cursor()
            # Create a placeholder string for the query, e.g., (?, ?, ?)
            placeholders = ', '.join('?' for _ in message_ids)
            query = f"UPDATE messages SET is_delivered = 1 WHERE id IN ({placeholders})"
            cursor.execute(query, message_ids)
            conn.commit()
            conn.close()
            print(f"Marked message IDs {message_ids} as delivered.")
        except sqlite3.Error as e:
            print(f"Database error while updating messages: {e}")


class DNSHandler(socketserver.BaseRequestHandler):
    """
    A simple UDP handler to process incoming DNS requests.
    """
    def handle(self):
        data, sock = self.request
        try:
            request = DNSRecord.parse(data)
            resolver = DNSChatResolver()
            reply = resolver.resolve(request)
            sock.sendto(reply.pack(), self.client_address)
        except Exception as e:
            print(f"Error handling request: {e}")

# --- Main entry point to run the server ---
if __name__ == "__main__":
    print(f"Starting DNS-as-a-Chat server on {HOST}:{PORT}...")
    server = socketserver.UDPServer((HOST, PORT), DNSHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server.")
        server.shutdown()

