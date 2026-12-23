-- secret/file.lua — APISIX secret manager "file"
--
-- Resolves $secret://file/<conf id>/<file name> to the content of that file in
-- the directory the secret object names (`dir`). The chart uses it for the
-- data-plane certificate: cert-manager renews the Kubernetes Secret, the
-- kubelet updates the mounted files, and APISIX reads them again when its
-- secret cache expires (300 s). No restart and no sync job.

local io = io

local _M = {
  schema = {
    type = "object",
    properties = { dir = { type = "string", minLength = 1 } },
    required = { "dir" },
  },
}

function _M.get(conf, key)
  -- a plain file name only: never a path out of `dir`
  if not key:match("^[%w_-][%w._-]*$") then
    return nil, "not a file name: " .. key
  end
  local f, err = io.open(conf.dir .. "/" .. key, "r")
  if not f then
    return nil, err
  end
  local content = f:read("*a")
  f:close()
  if not content or content == "" then
    return nil, "empty file: " .. key
  end
  return content
end

return _M
