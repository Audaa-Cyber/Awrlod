export class BodyTooLargeError extends Error {}
export class InvalidJsonBodyError extends Error {}

export async function parseJsonBody(request: Request): Promise<unknown> {
  const declaredLength = request.headers.get("content-length");
  if (declaredLength !== null) {
    const parsedLength = Number(declaredLength);
    if (!Number.isSafeInteger(parsedLength) || parsedLength < 0) {
      throw new InvalidJsonBodyError("Invalid Content-Length.");
    }
    if (parsedLength > 16_384) {
      throw new BodyTooLargeError("Request body is too large.");
    }
  }

  const reader = request.body?.getReader();
  if (!reader) throw new InvalidJsonBodyError("Request body is empty.");

  const chunks: Uint8Array[] = [];
  let total = 0;
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    total += value.byteLength;
    if (total > 16_384) {
      await reader.cancel();
      throw new BodyTooLargeError("Request body is too large.");
    }
    chunks.push(value);
  }

  const bytes = new Uint8Array(total);
  let offset = 0;
  for (const chunk of chunks) {
    bytes.set(chunk, offset);
    offset += chunk.byteLength;
  }

  try {
    return JSON.parse(new TextDecoder().decode(bytes)) as unknown;
  } catch {
    throw new InvalidJsonBodyError("Invalid JSON.");
  }
}
