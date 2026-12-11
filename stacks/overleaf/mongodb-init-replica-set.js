// Overleaf needs MongoDB as a replica set (transactions); a single member is enough.
rs.initiate({ _id: 'overleaf', members: [{ _id: 0, host: 'overleaf-mongo:27017' }] })
