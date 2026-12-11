# NET-5 — A panel makes the HTTP request an agent asks for from the network it stands on, and streams the answer back in numbered frames

## need

An agent working a customer's integration needs to see what a device on the customer's network answers over HTTP, the Home Assistant API or a device description, from the panel's own address and not from a server elsewhere. NET-4 gives raw sockets; this gives the request an agent means, with the method, headers and body of its choice, and the status, content type and whole body back, however large. It is a development tool: the plugin is in no shipped set and the MCP tool behind it is on the development instance only (DEC-185).

## accepts

- the plugin http-relay answers HREQ <rid> <METHOD> <url> <headers|-> <body|-> for GET, POST, PUT, DELETE and HEAD, headers a base64 JSON object of at most 8 string values and body base64; a line over 480 bytes, or a header Host, Content-Length, Transfer-Encoding or Connection, is refused naming the limit (host test)
- the answer is numbered frames @@HRES {rid, seq, n, b64} of at most 2048 body bytes, collected from the reads, and one end frame @@HEND {rid, seq, status, type, bytes} that also says cancelled or the error; 2048 bytes is 2732 base64 characters, a line of about 2.9 KB, inside the 6144-byte reply line of cap_control (host test)
- no buffer on the panel holds more than one frame, and no more than 4 frames go out beyond the last HACK <rid> <seq> the reader sent; with no HACK for 10 s the stream ends with an error, because esp-mqtt sends one queued message per pass of its task (QEMU against a 256 KB body, and with no HACK)
- one request is in flight; a second HREQ is refused while it runs, and after it ends, by cancel or by a lost link, the next request works (QEMU, server killed mid-body)
- HCANCEL <rid> stops the transfer at the next read, closes the connection and prints nothing itself, so the stream is the only writer on the reply sink (display-fleet#1473)
- cap_https_request_stream streams any method with headers and a body and reports status and content type; a redirect is returned, never followed; the other entry points behave as before (host tests, contract test)
- http-relay is in neither PANEL_SET nor the store's listed plugins; a development push composes it with mqtt-link (check)
- each request is noted on the console strip with its method, host, status and byte count and never a header value or a path
- frame encoder vectors in plugin/plugins/http-relay/test/frame_vectors.json are byte-exact in C and parsed by the MCP server's tests from a copy
