import pandas as pd
import yaml
from utils import get_neo4j_driver
from datetime import datetime

# Load config
with open('config.yaml', 'r') as f:
    cfg = yaml.safe_load(f)

# Read Excel file
print('Reading sample.xlsx...')
df = pd.read_excel('sample.xlsx')
print(f'Found {len(df)} records')

# Connect to Neo4j
print('\nConnecting to Neo4j...')
driver = get_neo4j_driver(cfg['neo4j']['uri'], cfg['neo4j']['user'], cfg['neo4j']['password'])

try:
    with driver.session() as session:
        # Insert each row as a Person node
        for idx, row in df.iterrows():
            # Convert datetime to string for Neo4j
            dob_str = row['dob'].strftime('%Y-%m-%d') if pd.notna(row['dob']) else None
            
            # Create Person node with all attributes
            query = '''
            CREATE (p:Person {
                name: $name,
                address: $address,
                city: $city,
                state: $state,
                phoneno: $phoneno,
                gender: $gender,
                mark: $mark,
                dob: $dob,
                domain: $domain,
                insurance: $insurance,
                mailid: $mailid
            })
            RETURN p.name as name
            '''
            
            result = session.run(
                query,
                name=str(row['Name']),
                address=str(row['Adress']),  # Note: Excel has typo "Adress"
                city=str(row['city ']).strip(),  # Note: Excel has trailing space
                state=str(row['state']),
                phoneno=int(row['phoneno']),
                gender=str(row['gender']),
                mark=int(row['mark']),
                dob=dob_str,
                domain=str(row['domain']),
                insurance=str(row['insurance']),
                mailid=str(row['mailid'])
            )
            
            record = result.single()
            print(f'  * Inserted: {record["name"]}')
        
        # Also link persons to their domain
        print('\nLinking persons to domains...')
        link_query = '''
        MATCH (p:Person)
        MERGE (d:Domain {name: p.domain})
        MERGE (p)-[:BELONGS_TO_DOMAIN]->(d)
        '''
        session.run(link_query)
        
        # Get summary
        print('\n=== Summary ===')
        count_result = session.run('MATCH (p:Person) RETURN count(p) as total')
        total = count_result.single()['total']
        print(f'Total Person nodes: {total}')
        
        domain_result = session.run(
            'MATCH (p:Person)-[:BELONGS_TO_DOMAIN]->(d:Domain) '
            'RETURN d.name as domain, count(p) as count'
        )
        print('\nPersons by domain:')
        for record in domain_result:
            print(f'  - {record["domain"]}: {record["count"]} persons')

finally:
    driver.close()

print('\n[Success] Data imported to Neo4j!')
