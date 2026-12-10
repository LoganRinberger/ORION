SELECT p.objID, p.ra, p.dec, p.type AS photo_type, f.psfWidth_r AS seeing,
       s.specObjID, s.class AS spec_class, s.zWarning
FROM PhotoObjAll p
JOIN Field f ON f.fieldID=p.fieldID
LEFT JOIN SpecObj s ON s.bestObjID=p.objID
WHERE p.run=752 AND p.rerun=301 AND p.camcol=5 AND p.field=482
AND p.mode IN (1,2) AND p.nChild=0 AND p.type IN (3,6)
ORDER BY p.objID
