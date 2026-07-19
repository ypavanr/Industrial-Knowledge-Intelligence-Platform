CREATE CONSTRAINT IF NOT EXISTS FOR (e:Entity) REQUIRE e.id IS UNIQUE;;

CREATE CONSTRAINT IF NOT EXISTS FOR (d:Document) REQUIRE d.id IS UNIQUE;;

MERGE (d:Document {id: 'TEST_edd94253'});

MERGE (e:Entity {id: 'ENT_04EE5611EB30'})
    SET e:Motor, e.name = 'AC Induction Motor', e.description = 'Main drive motor', e.page = 1;

MATCH (d:Document {id: 'TEST_edd94253'})
    MATCH (e:Entity {id: 'ENT_04EE5611EB30'})
    MERGE (e)-[:EXTRACTED_FROM]->(d);

MERGE (e:Entity {id: 'ENT_1EE243FB8F77'})
    SET e:Pump, e.name = 'Centrifugal Pump', e.description = 'Cooling pump', e.page = 1;

MATCH (d:Document {id: 'TEST_edd94253'})
    MATCH (e:Entity {id: 'ENT_1EE243FB8F77'})
    MERGE (e)-[:EXTRACTED_FROM]->(d);

MATCH (s:Entity {id: 'ENT_04EE5611EB30'})
    MATCH (t:Entity {id: 'ENT_1EE243FB8F77'})
    MERGE (s)-[r:CONNECTED_TO]->(t)
    SET r.evidence = 'Mocked relationship evidence.';

