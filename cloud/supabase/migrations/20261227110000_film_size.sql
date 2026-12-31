-- the biggest file the free plan takes is 50 MB; the studio itself stops at the upper size in studio/size.json
update storage.buckets set file_size_limit = 50000000 where id = 'films';
