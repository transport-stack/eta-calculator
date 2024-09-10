import csv

# opening the CSV file
from modules.helpers import slugify
from scripts.from_csv_create_db import sql_table

counter = 99999
urls = []
url_set = {}
with open('data/gtfs/stops.txt', mode='r') as file:
    # reading the CSV file
    csvFile = csv.reader(file)

    # displaying the contents of the CSV file
    for idx, lines in enumerate(csvFile):
        if idx == 0:
            continue
        # print(f"{lines} \t\t {slugify(lines[2])}-{lines[0]}")
        slugged_url = f"{slugify(lines[2])}-{lines[0]}"
        urls.append((slugged_url, int(lines[0])))

        # makes sure there's no duplicate
        assert slugged_url not in url_set
        url_set[slugged_url] = lines[0]
        counter -= 1
        if counter < 0:
            break

# takes above urls slugs list and creates DB from them
sql_table(urls)


