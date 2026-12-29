-- secret/openbao.lua — APISIX secret manager "openbao"
--
-- Resolves $secret://openbao/<conf id>/<path within the mount>/<field> in any
-- APISIX object. The chart uses it for the client certificates the gateway
-- presents to external APIs (instances.<class>.clientCertificates).
--
-- Why not APISIX's own "vault" manager: it reads body.data[<field>], which is
-- the kv version 1 response. The chart provisions kv version 2, where the
-- fields sit one level deeper (body.data.data), so it finds nothing.
--
-- Address, token, mount and kv version come from the OPENBAO_* environment
-- through openbao-client.lua, so the secret object in apisix.json is empty and
-- holds no token.
--
-- When OpenBao cannot be read, the last value this pod read is kept: this is
-- the gateway's own certificate, not a caller's right that can be revoked.

local core = require("apisix.core")
local bao  = require("openbao-client")

local _M = {
  schema = { type = "object" },
}

function _M.get(_, key)
  local path, field = key:match("^(.+)/([^/]+)$")
  if not path then
    return nil, "expected <path>/<field>, got: " .. key
  end

  local data, err, stale = bao.get(path, { stale_ttl = math.huge })
  if not data then
    return nil, "cannot read " .. path .. ": " .. tostring(err)
  end
  if stale then
    core.log.warn("openbao: ", path, " could not be refreshed (", err,
                  "); using the last value read")
  end
  if data[field] == nil then
    return nil, "field " .. field .. " not present at " .. path
  end
  return data[field]
end

return _M
