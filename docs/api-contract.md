# Awrlod API Contract

**Version:** 0.1  
**Status:** Initial implementation

The API currently supports URL inspection and platform availability only. It
does not retrieve metadata, enumerate media formats, or download media.

## Base path

`/api/v1`

## GET /health

Returns service health.

```json
{
  "status": "ok",
  "service": "awrlod-api"
}
```

## GET /platforms

Returns all target platforms and their integration state.

```json
{
  "platforms": [
    {
      "id": "youtube",
      "name": "YouTube",
      "integration_status": "unavailable"
    }
  ]
}
```

All five platforms are returned. Integrations remain unavailable until a
permitted access path has been verified and implemented.

## POST /inspect

Request:

```json
{
  "url": "https://youtu.be/example"
}
```

Successful response:

```json
{
  "platform": "youtube",
  "platform_name": "YouTube",
  "integration_status": "unavailable",
  "message": "This platform is recognized, but its permitted integration is not enabled. Awrlod has not fetched or stored this URL."
}
```

Invalid or unsupported URLs return HTTP 422 with a validation message.

## Privacy and operational notes

- Do not log request bodies or submitted URLs.
- Do not add URL values to analytics or persistent storage.
- Do not treat recognition as authorization to retrieve media.
- Future job and download endpoints require quota reservation, signed short-lived
  tokens, temporary storage, cleanup, and worker failure recovery.
