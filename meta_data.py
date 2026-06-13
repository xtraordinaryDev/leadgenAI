"""Static metadata for the search UI: US states, major cities per state, and
curated local-business niche categories.

The niche list is intentionally broad -- every category is phrased the way a
person would type it into Google Maps, which is exactly what the Places API
Text Search expects. Users can also type a fully custom niche or city in the
UI; this data just powers the guided dropdowns.
"""

US_STATES: list[dict] = [
    {"code": "AL", "name": "Alabama", "cities": ["Birmingham", "Montgomery", "Huntsville", "Mobile", "Tuscaloosa", "Hoover", "Dothan", "Auburn", "Decatur", "Madison", "Florence", "Gadsden"]},
    {"code": "AK", "name": "Alaska", "cities": ["Anchorage", "Fairbanks", "Juneau", "Wasilla", "Sitka", "Ketchikan", "Kenai", "Kodiak", "Palmer", "Homer"]},
    {"code": "AZ", "name": "Arizona", "cities": ["Phoenix", "Tucson", "Mesa", "Chandler", "Scottsdale", "Glendale", "Gilbert", "Tempe", "Peoria", "Surprise", "Yuma", "Flagstaff", "Goodyear", "Prescott"]},
    {"code": "AR", "name": "Arkansas", "cities": ["Little Rock", "Fort Smith", "Fayetteville", "Springdale", "Jonesboro", "North Little Rock", "Conway", "Rogers", "Bentonville", "Pine Bluff", "Hot Springs"]},
    {"code": "CA", "name": "California", "cities": ["Los Angeles", "San Diego", "San Jose", "San Francisco", "Fresno", "Sacramento", "Long Beach", "Oakland", "Bakersfield", "Anaheim", "Riverside", "Santa Ana", "Irvine", "Stockton", "Chula Vista", "Fremont", "Santa Barbara", "Pasadena", "Temecula", "Santa Rosa"]},
    {"code": "CO", "name": "Colorado", "cities": ["Denver", "Colorado Springs", "Aurora", "Fort Collins", "Lakewood", "Thornton", "Arvada", "Westminster", "Pueblo", "Boulder", "Greeley", "Longmont", "Castle Rock", "Grand Junction"]},
    {"code": "CT", "name": "Connecticut", "cities": ["Bridgeport", "New Haven", "Stamford", "Hartford", "Waterbury", "Norwalk", "Danbury", "New Britain", "Bristol", "Meriden", "West Hartford", "Greenwich"]},
    {"code": "DE", "name": "Delaware", "cities": ["Wilmington", "Dover", "Newark", "Middletown", "Smyrna", "Milford", "Seaford", "Georgetown", "Rehoboth Beach", "Lewes"]},
    {"code": "DC", "name": "District of Columbia", "cities": ["Washington"]},
    {"code": "FL", "name": "Florida", "cities": ["Jacksonville", "Miami", "Tampa", "Orlando", "St. Petersburg", "Hialeah", "Tallahassee", "Fort Lauderdale", "Port St. Lucie", "Cape Coral", "Pembroke Pines", "Hollywood", "Gainesville", "Clearwater", "Palm Bay", "West Palm Beach", "Lakeland", "Panama City", "Pensacola", "Sarasota", "Naples", "Ocala", "Destin", "Fort Myers", "Daytona Beach", "Boca Raton", "Kissimmee", "Melbourne"]},
    {"code": "GA", "name": "Georgia", "cities": ["Atlanta", "Augusta", "Columbus", "Macon", "Savannah", "Athens", "Sandy Springs", "Roswell", "Johns Creek", "Albany", "Warner Robins", "Alpharetta", "Marietta", "Valdosta", "Smyrna"]},
    {"code": "HI", "name": "Hawaii", "cities": ["Honolulu", "Pearl City", "Hilo", "Kailua", "Waipahu", "Kaneohe", "Kahului", "Ewa Beach", "Kapolei", "Kihei", "Kailua-Kona"]},
    {"code": "ID", "name": "Idaho", "cities": ["Boise", "Meridian", "Nampa", "Idaho Falls", "Pocatello", "Caldwell", "Coeur d'Alene", "Twin Falls", "Post Falls", "Lewiston", "Eagle"]},
    {"code": "IL", "name": "Illinois", "cities": ["Chicago", "Aurora", "Naperville", "Joliet", "Rockford", "Springfield", "Elgin", "Peoria", "Champaign", "Waukegan", "Cicero", "Bloomington", "Schaumburg", "Evanston", "Decatur"]},
    {"code": "IN", "name": "Indiana", "cities": ["Indianapolis", "Fort Wayne", "Evansville", "South Bend", "Carmel", "Fishers", "Bloomington", "Hammond", "Gary", "Lafayette", "Muncie", "Terre Haute", "Noblesville", "Kokomo"]},
    {"code": "IA", "name": "Iowa", "cities": ["Des Moines", "Cedar Rapids", "Davenport", "Sioux City", "Iowa City", "West Des Moines", "Ames", "Waterloo", "Council Bluffs", "Ankeny", "Dubuque", "Urbandale"]},
    {"code": "KS", "name": "Kansas", "cities": ["Wichita", "Overland Park", "Kansas City", "Olathe", "Topeka", "Lawrence", "Shawnee", "Manhattan", "Lenexa", "Salina", "Hutchinson"]},
    {"code": "KY", "name": "Kentucky", "cities": ["Louisville", "Lexington", "Bowling Green", "Owensboro", "Covington", "Richmond", "Georgetown", "Florence", "Hopkinsville", "Nicholasville", "Elizabethtown", "Paducah"]},
    {"code": "LA", "name": "Louisiana", "cities": ["New Orleans", "Baton Rouge", "Shreveport", "Lafayette", "Lake Charles", "Kenner", "Bossier City", "Monroe", "Alexandria", "Houma", "Slidell"]},
    {"code": "ME", "name": "Maine", "cities": ["Portland", "Lewiston", "Bangor", "South Portland", "Auburn", "Biddeford", "Sanford", "Augusta", "Saco", "Westbrook", "Brunswick"]},
    {"code": "MD", "name": "Maryland", "cities": ["Baltimore", "Columbia", "Germantown", "Silver Spring", "Frederick", "Waldorf", "Glen Burnie", "Gaithersburg", "Rockville", "Ellicott City", "Bethesda", "Annapolis", "Towson", "Bowie"]},
    {"code": "MA", "name": "Massachusetts", "cities": ["Boston", "Worcester", "Springfield", "Cambridge", "Lowell", "Brockton", "Quincy", "Lynn", "New Bedford", "Fall River", "Newton", "Somerville", "Framingham", "Plymouth"]},
    {"code": "MI", "name": "Michigan", "cities": ["Detroit", "Grand Rapids", "Warren", "Sterling Heights", "Ann Arbor", "Lansing", "Flint", "Dearborn", "Livonia", "Troy", "Kalamazoo", "Farmington Hills", "Novi", "Traverse City"]},
    {"code": "MN", "name": "Minnesota", "cities": ["Minneapolis", "St. Paul", "Rochester", "Duluth", "Bloomington", "Brooklyn Park", "Plymouth", "Woodbury", "Maple Grove", "St. Cloud", "Eagan", "Eden Prairie", "Burnsville"]},
    {"code": "MS", "name": "Mississippi", "cities": ["Jackson", "Gulfport", "Southaven", "Biloxi", "Hattiesburg", "Olive Branch", "Tupelo", "Meridian", "Greenville", "Madison", "Oxford", "Pearl"]},
    {"code": "MO", "name": "Missouri", "cities": ["Kansas City", "St. Louis", "Springfield", "Columbia", "Independence", "Lee's Summit", "O'Fallon", "St. Joseph", "St. Charles", "Blue Springs", "Joplin", "Chesterfield"]},
    {"code": "MT", "name": "Montana", "cities": ["Billings", "Missoula", "Great Falls", "Bozeman", "Butte", "Helena", "Kalispell", "Havre", "Anaconda", "Miles City", "Whitefish"]},
    {"code": "NE", "name": "Nebraska", "cities": ["Omaha", "Lincoln", "Bellevue", "Grand Island", "Kearney", "Fremont", "Hastings", "Norfolk", "North Platte", "Papillion", "Columbus"]},
    {"code": "NV", "name": "Nevada", "cities": ["Las Vegas", "Henderson", "Reno", "North Las Vegas", "Sparks", "Carson City", "Fernley", "Elko", "Mesquite", "Boulder City", "Pahrump"]},
    {"code": "NH", "name": "New Hampshire", "cities": ["Manchester", "Nashua", "Concord", "Derry", "Dover", "Rochester", "Salem", "Merrimack", "Keene", "Portsmouth", "Laconia"]},
    {"code": "NJ", "name": "New Jersey", "cities": ["Newark", "Jersey City", "Paterson", "Elizabeth", "Edison", "Woodbridge", "Lakewood", "Toms River", "Hamilton", "Trenton", "Clifton", "Cherry Hill", "Brick", "Camden", "Princeton"]},
    {"code": "NM", "name": "New Mexico", "cities": ["Albuquerque", "Las Cruces", "Rio Rancho", "Santa Fe", "Roswell", "Farmington", "Clovis", "Hobbs", "Alamogordo", "Carlsbad", "Los Lunas"]},
    {"code": "NY", "name": "New York", "cities": ["New York", "Buffalo", "Rochester", "Yonkers", "Syracuse", "Albany", "New Rochelle", "Mount Vernon", "Schenectady", "Utica", "White Plains", "Troy", "Niagara Falls", "Binghamton", "Long Island City", "Brooklyn", "Queens", "Staten Island", "Bronx"]},
    {"code": "NC", "name": "North Carolina", "cities": ["Charlotte", "Raleigh", "Greensboro", "Durham", "Winston-Salem", "Fayetteville", "Cary", "Wilmington", "High Point", "Concord", "Asheville", "Greenville", "Gastonia", "Jacksonville", "Chapel Hill"]},
    {"code": "ND", "name": "North Dakota", "cities": ["Fargo", "Bismarck", "Grand Forks", "Minot", "West Fargo", "Williston", "Dickinson", "Mandan", "Jamestown", "Wahpeton"]},
    {"code": "OH", "name": "Ohio", "cities": ["Columbus", "Cleveland", "Cincinnati", "Toledo", "Akron", "Dayton", "Parma", "Canton", "Youngstown", "Lorain", "Hamilton", "Springfield", "Dublin", "Westerville"]},
    {"code": "OK", "name": "Oklahoma", "cities": ["Oklahoma City", "Tulsa", "Norman", "Broken Arrow", "Edmond", "Lawton", "Moore", "Midwest City", "Stillwater", "Enid", "Owasso", "Bartlesville"]},
    {"code": "OR", "name": "Oregon", "cities": ["Portland", "Salem", "Eugene", "Gresham", "Hillsboro", "Beaverton", "Bend", "Medford", "Springfield", "Corvallis", "Albany", "Tigard"]},
    {"code": "PA", "name": "Pennsylvania", "cities": ["Philadelphia", "Pittsburgh", "Allentown", "Erie", "Reading", "Scranton", "Bethlehem", "Lancaster", "Harrisburg", "Altoona", "York", "State College", "Wilkes-Barre"]},
    {"code": "RI", "name": "Rhode Island", "cities": ["Providence", "Warwick", "Cranston", "Pawtucket", "East Providence", "Woonsocket", "Newport", "Central Falls", "Westerly", "North Providence"]},
    {"code": "SC", "name": "South Carolina", "cities": ["Charleston", "Columbia", "North Charleston", "Mount Pleasant", "Rock Hill", "Greenville", "Summerville", "Goose Creek", "Sumter", "Hilton Head Island", "Florence", "Spartanburg", "Myrtle Beach"]},
    {"code": "SD", "name": "South Dakota", "cities": ["Sioux Falls", "Rapid City", "Aberdeen", "Brookings", "Watertown", "Mitchell", "Yankton", "Pierre", "Huron", "Spearfish"]},
    {"code": "TN", "name": "Tennessee", "cities": ["Nashville", "Memphis", "Knoxville", "Chattanooga", "Clarksville", "Murfreesboro", "Franklin", "Jackson", "Johnson City", "Bartlett", "Hendersonville", "Kingsport", "Smyrna", "Cleveland"]},
    {"code": "TX", "name": "Texas", "cities": ["Houston", "San Antonio", "Dallas", "Austin", "Fort Worth", "El Paso", "Arlington", "Corpus Christi", "Plano", "Laredo", "Lubbock", "Garland", "Irving", "Frisco", "Amarillo", "McKinney", "Grand Prairie", "Brownsville", "Killeen", "Pasadena", "Waco", "Midland", "Denton", "College Station", "Round Rock", "Tyler"]},
    {"code": "UT", "name": "Utah", "cities": ["Salt Lake City", "West Valley City", "Provo", "West Jordan", "Orem", "Sandy", "St. George", "Ogden", "Layton", "South Jordan", "Lehi", "Logan", "Draper"]},
    {"code": "VT", "name": "Vermont", "cities": ["Burlington", "South Burlington", "Rutland", "Essex Junction", "Bennington", "Brattleboro", "Montpelier", "Barre", "Williston", "St. Albans"]},
    {"code": "VA", "name": "Virginia", "cities": ["Virginia Beach", "Norfolk", "Chesapeake", "Richmond", "Newport News", "Alexandria", "Hampton", "Roanoke", "Portsmouth", "Suffolk", "Lynchburg", "Harrisonburg", "Charlottesville", "Fredericksburg", "Arlington"]},
    {"code": "WA", "name": "Washington", "cities": ["Seattle", "Spokane", "Tacoma", "Vancouver", "Bellevue", "Kent", "Everett", "Renton", "Spokane Valley", "Federal Way", "Yakima", "Kirkland", "Bellingham", "Olympia", "Redmond"]},
    {"code": "WV", "name": "West Virginia", "cities": ["Charleston", "Huntington", "Morgantown", "Parkersburg", "Wheeling", "Martinsburg", "Fairmont", "Beckley", "Clarksburg", "South Charleston"]},
    {"code": "WI", "name": "Wisconsin", "cities": ["Milwaukee", "Madison", "Green Bay", "Kenosha", "Racine", "Appleton", "Waukesha", "Eau Claire", "Oshkosh", "Janesville", "West Allis", "La Crosse", "Sheboygan", "Wausau"]},
    {"code": "WY", "name": "Wyoming", "cities": ["Cheyenne", "Casper", "Laramie", "Gillette", "Rock Springs", "Sheridan", "Green River", "Evanston", "Riverton", "Jackson", "Cody"]},
]

NICHE_CATEGORIES: list[dict] = [
    {"group": "Health & Medical", "niches": [
        "dentist", "orthodontist", "physical therapy clinic", "chiropractor",
        "optometrist", "dermatologist", "urgent care clinic", "med spa",
        "mental health counselor", "veterinary clinic", "home health care agency",
        "acupuncture clinic",
    ]},
    {"group": "Home Services", "niches": [
        "plumber", "electrician", "roofing contractor", "hvac contractor",
        "landscaping company", "lawn care service", "pest control service",
        "painting contractor", "general contractor", "handyman service",
        "garage door repair", "tree service", "pressure washing service",
        "fence contractor", "flooring contractor", "pool cleaning service",
        "locksmith", "gutter cleaning service", "window cleaning service",
        "septic tank service", "appliance repair service", "carpet cleaning service",
    ]},
    {"group": "Auto & Transport", "niches": [
        "auto repair shop", "auto body shop", "auto detailing service",
        "tire shop", "car wash", "towing service", "transmission repair shop",
        "windshield repair service", "motorcycle repair shop",
    ]},
    {"group": "Food & Hospitality", "niches": [
        "restaurant", "cafe", "bakery", "food truck", "catering service",
        "bar", "pizza restaurant", "ice cream shop", "juice bar",
    ]},
    {"group": "Beauty & Wellness", "niches": [
        "hair salon", "barber shop", "nail salon", "day spa",
        "massage therapist", "tattoo studio", "lash studio",
        "tanning salon", "waxing salon",
    ]},
    {"group": "Fitness & Recreation", "niches": [
        "gym", "yoga studio", "pilates studio", "martial arts school",
        "personal trainer", "dance studio", "crossfit gym",
        "swim school", "golf instructor",
    ]},
    {"group": "Professional Services", "niches": [
        "law firm", "accounting firm", "insurance agency",
        "real estate agency", "financial advisor", "property management company",
        "staffing agency", "notary public", "tax preparation service",
    ]},
    {"group": "Pets", "niches": [
        "pet groomer", "dog boarding kennel", "dog trainer",
        "pet store", "pet sitting service",
    ]},
    {"group": "Retail & Local Shops", "niches": [
        "furniture store", "jewelry store", "florist",
        "boutique clothing store", "bike shop", "antique store",
        "vape shop", "garden center",
    ]},
    {"group": "Events & Family", "niches": [
        "photographer", "wedding planner", "event venue", "dj service",
        "daycare center", "tutoring center", "music school",
        "driving school", "party rental service",
    ]},
    {"group": "Moving & Storage", "niches": [
        "moving company", "storage facility", "junk removal service",
        "dry cleaner", "laundromat",
    ]},
]


def get_state(code: str) -> dict | None:
    code = (code or "").strip().upper()
    for state in US_STATES:
        if state["code"] == code:
            return state
    return None


def all_niches() -> list[str]:
    return [niche for group in NICHE_CATEGORIES for niche in group["niches"]]
