"""Small, source-attributed reference packs. These are not generated answers."""

from __future__ import annotations

from dataclasses import dataclass

from solvex.core.models import Subject


@dataclass(frozen=True, slots=True)
class ReferenceEntry:
    subject: Subject
    title: str
    triggers: tuple[str, ...]
    summary: str
    key_points: tuple[str, ...]
    source: str


PACKS: tuple[ReferenceEntry, ...] = (
    ReferenceEntry(
        subject=Subject.BIOLOGY,
        title="Photosynthesis",
        triggers=("photosynthesis", "chlorophyll", "calvin cycle"),
        summary=(
            "Photosynthesis is the process by which plants, algae, and cyanobacteria use "
            "light energy to convert carbon dioxide and water into glucose and oxygen."
        ),
        key_points=(
            "Chlorophyll in chloroplasts absorbs light energy.",
            "The light-dependent reactions produce ATP and NADPH and release oxygen.",
            "The Calvin cycle uses ATP and NADPH to fix carbon dioxide into sugar.",
        ),
        source="OpenStax Biology 2e, chapter 8 (CC BY 4.0).",
    ),
    ReferenceEntry(
        subject=Subject.BIOLOGY,
        title="Cellular respiration",
        triggers=("cellular respiration", "glycolysis", "krebs cycle", "electron transport"),
        summary=(
            "Cellular respiration releases usable energy from glucose through glycolysis, "
            "the Krebs cycle, and oxidative phosphorylation, producing ATP."
        ),
        key_points=(
            "Glycolysis splits glucose in the cytoplasm and yields a small amount of ATP.",
            "The Krebs cycle runs in the mitochondrial matrix and releases carbon dioxide.",
            "The electron transport chain uses oxygen and produces most of the ATP.",
        ),
        source="OpenStax Biology 2e, chapter 7 (CC BY 4.0).",
    ),
    ReferenceEntry(
        subject=Subject.BIOLOGY,
        title="Mitosis",
        triggers=("mitosis", "cell division", "prophase", "anaphase"),
        summary=(
            "Mitosis is nuclear division that produces two genetically identical diploid "
            "daughter cells, usually followed by cytokinesis."
        ),
        key_points=(
            "Chromosomes condense and the spindle forms during prophase.",
            "Chromosomes align at the metaphase plate and separate during anaphase.",
            "Nuclear envelopes re-form in telophase before the cell divides.",
        ),
        source="OpenStax Biology 2e, chapter 10 (CC BY 4.0).",
    ),
    ReferenceEntry(
        subject=Subject.BIOLOGY,
        title="DNA and gene expression",
        triggers=("dna", "double helix", "gene expression", "transcription", "translation"),
        summary=(
            "DNA stores hereditary information in a double helix. Genes are expressed when "
            "DNA is transcribed into RNA and RNA is translated into protein."
        ),
        key_points=(
            "Complementary base pairs are adenine-thymine and cytosine-guanine.",
            "Transcription copies a DNA sequence into messenger RNA.",
            "Ribosomes translate mRNA codons into a sequence of amino acids.",
        ),
        source="OpenStax Biology 2e, chapters 14-15 (CC BY 4.0).",
    ),
    ReferenceEntry(
        subject=Subject.BIOLOGY,
        title="Natural selection",
        triggers=("natural selection", "evolution by selection", "darwin", "adaptation"),
        summary=(
            "Natural selection is the differential survival and reproduction of individuals "
            "with inherited traits that fit their environment."
        ),
        key_points=(
            "Populations vary, and much of that variation is inherited.",
            "More offspring are produced than can survive in a given environment.",
            "Traits that improve survival or reproduction become more common over generations.",
        ),
        source="OpenStax Biology 2e, chapter 18 (CC BY 4.0).",
    ),
    ReferenceEntry(
        subject=Subject.HISTORY,
        title="Causes of World War I",
        triggers=("world war i", "first world war", "wwi", "assassination of franz ferdinand"),
        summary=(
            "World War I grew from rival alliance systems, militarism, imperial competition, "
            "and nationalism, with the 1914 assassination of Archduke Franz Ferdinand as the "
            "immediate trigger."
        ),
        key_points=(
            "The Triple Alliance and Triple Entente turned a regional dispute into a wider war.",
            "Arms races and mobilization plans made escalation difficult to stop.",
            "Imperial rivalry and nationalist claims in the Balkans raised tensions.",
        ),
        source="Encyclopaedia Britannica, 'World War I' (accessed 2026).",
    ),
    ReferenceEntry(
        subject=Subject.HISTORY,
        title="French Revolution",
        triggers=("french revolution", "bastille", "estates-general", "reign of terror"),
        summary=(
            "The French Revolution began in 1789 amid fiscal crisis, social inequality, and "
            "demands for political representation, and transformed France before Napoleon's "
            "rise."
        ),
        key_points=(
            "The Estates-General met in 1789 and the Third Estate declared itself a "
            "National Assembly.",
            "The storming of the Bastille on 14 July 1789 became a symbol of the revolt.",
            "The Revolution produced the Declaration of the Rights of Man and a republic, "
            "followed by the Reign of Terror.",
        ),
        source="Encyclopaedia Britannica, 'French Revolution' (accessed 2026).",
    ),
    ReferenceEntry(
        subject=Subject.HISTORY,
        title="Industrial Revolution",
        triggers=("industrial revolution", "steam engine", "factory system", "industrialization"),
        summary=(
            "The Industrial Revolution was the transition from hand production to machine "
            "manufacturing, beginning in Britain in the eighteenth century and spreading "
            "across Europe and North America."
        ),
        key_points=(
            "Steam power, coal, iron, and mechanized textiles transformed production.",
            "Factories and railways drew workers into cities and changed daily life.",
            "Economic growth came with poor working conditions, pollution, and social unrest.",
        ),
        source="Encyclopaedia Britannica, 'Industrial Revolution' (accessed 2026).",
    ),
    ReferenceEntry(
        subject=Subject.HISTORY,
        title="Cold War",
        triggers=("cold war", "containment", "nato", "warsaw pact", "soviet union"),
        summary=(
            "The Cold War was a strategic rivalry between the United States and the Soviet "
            "Union and their allies from the late 1940s until 1991, fought through alliances, "
            "proxy conflicts, and nuclear deterrence."
        ),
        key_points=(
            "Containment guided US policy toward Soviet expansion.",
            "NATO and the Warsaw Pact divided much of Europe into rival blocs.",
            "Proxy wars and nuclear competition raised the risk of direct confrontation.",
        ),
        source="Encyclopaedia Britannica, 'Cold War' (accessed 2026).",
    ),
    ReferenceEntry(
        subject=Subject.HISTORY,
        title="Treaty of Versailles",
        triggers=("treaty of versailles", "versailles treaty"),
        summary=(
            "The Treaty of Versailles, signed in 1919, formally ended the First World War "
            "between Germany and the Allied powers and imposed territorial, military, and "
            "financial terms on Germany."
        ),
        key_points=(
            "Germany accepted responsibility for the war in the war-guilt clause.",
            "Germany lost territory and faced limits on its armed forces.",
            "Reparations and the treaty's terms contributed to lasting political resentment.",
        ),
        source="Encyclopaedia Britannica, 'Treaty of Versailles' (accessed 2026).",
    ),
    ReferenceEntry(
        subject=Subject.GEOGRAPHY,
        title="The water cycle",
        triggers=("water cycle", "hydrologic cycle", "evaporation", "precipitation"),
        summary=(
            "The water cycle is the continuous movement of water between the ocean, "
            "atmosphere, and land through evaporation, condensation, precipitation, and "
            "runoff."
        ),
        key_points=(
            "Evaporation and transpiration move water vapor into the atmosphere.",
            "Condensation forms clouds; precipitation returns water to the surface.",
            "Runoff and infiltration move water through rivers, soil, and groundwater.",
        ),
        source="USGS Water Science School, 'The Water Cycle' (public domain).",
    ),
    ReferenceEntry(
        subject=Subject.GEOGRAPHY,
        title="Plate tectonics",
        triggers=(
            "plate tectonics",
            "tectonic plates",
            "divergent boundary",
            "convergent boundary",
        ),
        summary=(
            "Plate tectonics describes the movement of rigid lithospheric plates over the "
            "asthenosphere and explains earthquakes, volcanoes, mountain building, and "
            "continental drift."
        ),
        key_points=(
            "Divergent boundaries create new crust where plates move apart.",
            "Convergent boundaries can produce subduction, mountains, and volcanoes.",
            "Transform boundaries produce lateral motion and frequent earthquakes.",
        ),
        source="USGS, 'Plate Tectonics' (public domain).",
    ),
    ReferenceEntry(
        subject=Subject.GEOGRAPHY,
        title="Climate zones",
        triggers=("climate zones", "koppen", "tropical climate", "polar climate"),
        summary=(
            "Climate zones are broad regions grouped by temperature and precipitation "
            "patterns; the Köppen system is a common classification into tropical, dry, "
            "temperate, continental, and polar climates."
        ),
        key_points=(
            "Tropical climates are warm year-round with high rainfall in wet seasons.",
            "Dry climates include deserts and semi-arid regions with low precipitation.",
            "Polar and highland climates are cold because of latitude or elevation.",
        ),
        source="Encyclopaedia Britannica, 'Köppen climate classification' (accessed 2026).",
    ),
    ReferenceEntry(
        subject=Subject.GEOGRAPHY,
        title="Erosion",
        triggers=("erosion", "weathering", "deposition", "glacier"),
        summary=(
            "Erosion is the transport of weathered rock and soil by water, wind, ice, or "
            "gravity; deposition occurs when the transported material is dropped."
        ),
        key_points=(
            "Weathering breaks rock down in place; erosion moves the material away.",
            "Flowing water, waves, glaciers, and wind are common erosion agents.",
            "Deposition builds deltas, dunes, moraines, and other landforms.",
        ),
        source="USGS, 'Erosion and Sedimentation' (public domain).",
    ),
    ReferenceEntry(
        subject=Subject.GEOGRAPHY,
        title="Capital of France",
        triggers=("capital of france", "france capital"),
        summary="Paris is the capital and largest city of France, located on the Seine River.",
        key_points=(
            "Paris is France's political, cultural, and economic centre.",
            "The city lies in the Île-de-France region.",
            "The Seine flows through Paris.",
        ),
        source="Encyclopaedia Britannica, 'Paris' (accessed 2026).",
    ),
    ReferenceEntry(
        subject=Subject.LITERATURE,
        title="Hamlet",
        triggers=("hamlet", "prince of denmark", "shakespeare tragedy"),
        summary=(
            "William Shakespeare's Hamlet is a tragedy about Prince Hamlet's attempt to "
            "avenge his father's murder and the uncertainty and corruption that surround it."
        ),
        key_points=(
            "Hamlet delays action while testing the ghost's claim and Claudius's guilt.",
            "Recurring themes include revenge, mortality, corruption, and action versus inaction.",
            "The play ends with a cascade of deaths, including Hamlet's own.",
        ),
        source="Folger Shakespeare Library, 'Hamlet' (accessed 2026).",
    ),
    ReferenceEntry(
        subject=Subject.LITERATURE,
        title="Macbeth",
        triggers=("macbeth", "lady macbeth", "scottish play"),
        summary=(
            "Shakespeare's Macbeth traces a Scottish nobleman's rise to kingship through "
            "prophecy and murder, and his destruction by ambition and guilt."
        ),
        key_points=(
            "The witches' prophecy plants the idea of kingship in Macbeth's mind.",
            "Lady Macbeth drives the murder of King Duncan and later unravels.",
            "The play explores ambition, guilt, fate, and the abuse of power.",
        ),
        source="Folger Shakespeare Library, 'Macbeth' (accessed 2026).",
    ),
    ReferenceEntry(
        subject=Subject.LITERATURE,
        title="Romeo and Juliet",
        triggers=("romeo and juliet", "romeo", "juliet"),
        summary=(
            "Shakespeare's Romeo and Juliet is a tragedy about two young lovers from feuding "
            "families in Verona whose secret marriage ends in death."
        ),
        key_points=(
            "The Montague-Capulet feud shapes every choice the lovers make.",
            "The balcony scene and secret marriage intensify the conflict.",
            "Themes include love, fate, haste, and the destructive cost of family honour.",
        ),
        source="Folger Shakespeare Library, 'Romeo and Juliet' (accessed 2026).",
    ),
    ReferenceEntry(
        subject=Subject.LITERATURE,
        title="Pride and Prejudice",
        triggers=("pride and prejudice", "elizabeth bennet", "mr darcy", "jane austen"),
        summary=(
            "Jane Austen's Pride and Prejudice follows Elizabeth Bennet and Fitzwilliam Darcy "
            "as they overcome pride, prejudice, and social expectations."
        ),
        key_points=(
            "The novel satirizes marriage markets and class anxiety in Regency England.",
            "Elizabeth's judgments and Darcy's pride must both be revised.",
            "Themes include reputation, wealth, family, and self-knowledge.",
        ),
        source="Encyclopaedia Britannica, 'Pride and Prejudice' (accessed 2026).",
    ),
    ReferenceEntry(
        subject=Subject.LITERATURE,
        title="Nineteen Eighty-Four",
        triggers=("1984", "nineteen eighty-four", "george orwell", "big brother"),
        summary=(
            "George Orwell's Nineteen Eighty-Four depicts a totalitarian state that controls "
            "language, records, and private life, and follows Winston Smith's doomed resistance."
        ),
        key_points=(
            "The Party uses surveillance, propaganda, and Newspeak to maintain power.",
            "Winston's affair with Julia becomes an act of political defiance.",
            "Themes include totalitarianism, truth, language, and the erosion of privacy.",
        ),
        source="Encyclopaedia Britannica, 'Nineteen Eighty-four' (accessed 2026).",
    ),
    ReferenceEntry(
        subject=Subject.LITERATURE,
        title="Metaphor and simile",
        triggers=("metaphor", "simile", "figure of speech"),
        summary=(
            "A metaphor states that one thing is another; a simile compares two things using "
            "'like' or 'as'. Both are figures of speech that create meaning through comparison."
        ),
        key_points=(
            "Metaphor: 'The classroom was a zoo.'",
            "Simile: 'The classroom was like a zoo.'",
            "Similes make the comparison explicit; metaphors imply it.",
        ),
        source="Purdue Online Writing Lab, 'Figures of Speech' (accessed 2026).",
    ),
    ReferenceEntry(
        subject=Subject.BIOLOGY,
        title="Cell structure and organelles",
        triggers=("cell structure", "organelles", "mitochondria", "cell membrane"),
        summary=(
            "Cells are the basic structural and functional units of living organisms. "
            "Eukaryotic cells contain membrane-bound organelles that carry out specialised "
            "tasks."
        ),
        key_points=(
            "The cell membrane regulates movement of substances into and out of the cell.",
            "The nucleus stores most of the cell's DNA and helps regulate gene expression.",
            "Mitochondria produce much of the ATP used by eukaryotic cells.",
            "Ribosomes build proteins; the endoplasmic reticulum and Golgi apparatus help "
            "process them."
        ),
        ),
        source="OpenStax Biology 2e, chapter 4 (CC BY 4.0).",
    ),
    ReferenceEntry(
        subject=Subject.BIOLOGY,
        title="Mendelian genetics",
        triggers=(
            "mendelian genetics",
            "punnett square",
            "dominant allele",
            "recessive allele",
            "allele",
        ),
        summary=(
            "Mendelian genetics describes inheritance patterns in which traits are "
            "influenced by alleles passed from parents to offspring."
        ),
        key_points=(
            "An organism inherits two alleles for many genes, one from each parent.",
            "A dominant allele can determine a phenotype when only one copy is present.",
            "A Punnett square organises possible allele combinations; it predicts "
            "probabilities, not guarantees."
        ),
        ),
        source="OpenStax Biology 2e, chapter 12 (CC BY 4.0).",
    ),
    ReferenceEntry(
        subject=Subject.BIOLOGY,
        title="Ecosystems and energy flow",
        triggers=("ecosystem", "food web", "trophic level", "energy pyramid"),
        summary=(
            "An ecosystem includes organisms and the physical environment they interact "
            "with. Energy flows through food chains and food webs while matter is recycled."
        ),
        key_points=(
            "Producers capture energy, usually from sunlight, and form the base of many food webs.",
            "Consumers obtain energy by eating other organisms; decomposers break down "
            "organic matter."
        ),
            "Less usable energy is available at higher trophic levels because energy is "
            "lost between transfers."
        ),
        ),
        source="OpenStax Biology 2e, chapter 46 (CC BY 4.0).",
    ),
    ReferenceEntry(
        subject=Subject.HISTORY,
        title="The Ottoman Empire",
        triggers=("ottoman empire", "ottomans", "ottoman state"),
        summary=(
            "The Ottoman Empire was a long-lived state founded in Anatolia that expanded "
            "across Southeastern Europe, Western Asia, and North Africa, with Istanbul as "
            "its imperial capital."
        ),
        key_points=(
            "The empire developed from a frontier principality into a major "
            "multi-continental power."
        ),
            "Mehmed II's conquest of Constantinople in 1453 made the city the Ottoman capital.",
            "Its institutions and society included diverse religious and linguistic communities.",
            "The empire ended after the First World War; the Republic of Türkiye was "
            "established in 1923."
        ),
        ),
        source="Encyclopaedia Britannica, 'Ottoman Empire' (accessed 2026).",
    ),
    ReferenceEntry(
        subject=Subject.HISTORY,
        title="World War II",
        triggers=("world war ii", "second world war", "wwii"),
        summary=(
            "World War II was a global conflict from 1939 to 1945 involving the Axis powers "
            "and the Allied powers, reshaping international politics and leading to the "
            "creation of the United Nations."
        ),
        key_points=(
            "Germany's invasion of Poland in September 1939 began the war in Europe.",
            "The conflict expanded across Europe, North Africa, Asia, and the Pacific.",
            "The Holocaust was the systematic genocide of six million European Jews by Nazi "
            "Germany and its collaborators."
        ),
            "The war ended in 1945 and accelerated the emergence of the United States and "
            "Soviet Union as superpowers."
        ),
        ),
        source="Encyclopaedia Britannica, 'World War II' (accessed 2026).",
    ),
    ReferenceEntry(
        subject=Subject.HISTORY,
        title="The Renaissance",
        triggers=("renaissance", "renaissance humanism", "renaissance art"),
        summary=(
            "The Renaissance was a period of renewed interest in classical learning and "
            "major developments in art, literature, science, and political thought, "
            "beginning in Italy and spreading across Europe."
        ),
        key_points=(
            "Humanism emphasised the study of classical texts and human potential.",
            "Patronage from courts, churches, and wealthy families supported artists and scholars.",
            "Developments in perspective, printing, and scientific inquiry changed European "
            "culture."
        ),
        ),
        source="Encyclopaedia Britannica, 'Renaissance' (accessed 2026).",
    ),
    ReferenceEntry(
        subject=Subject.GEOGRAPHY,
        title="Earthquakes and volcanoes",
        triggers=("earthquake", "volcano", "seismic waves", "magma"),
        summary=(
            "Earthquakes occur when stress is released along faults, while volcanoes form "
            "where magma reaches the surface. Both are strongly associated with tectonic "
            "processes."
        ),
        key_points=(
            "Earthquake waves travel through Earth and are recorded by seismometers.",
            "Many earthquakes and volcanoes occur near plate boundaries.",
            "Volcanic activity can create new landforms but also presents hazards to nearby "
            "communities."
        ),
        ),
        source=(
            "United States Geological Survey (USGS), Earthquake and Volcano Hazards Program "
            "(public domain)."
        ),
    ),
    ReferenceEntry(
        subject=Subject.GEOGRAPHY,
        title="Rivers and drainage basins",
        triggers=("river system", "drainage basin", "watershed", "tributary"),
        summary=(
            "A drainage basin is the area of land from which water drains into a river "
            "system. Tributaries join the main river, which carries water toward a lake, "
            "sea, or ocean."
        ),
        key_points=(
            "A watershed boundary separates neighbouring drainage basins.",
            "Tributaries increase the volume of water flowing through the main channel.",
            "Runoff, infiltration, evaporation, and human water use affect river flow.",
        ),
        source="USGS Water Science School, surface-water and watershed resources (public domain).",
    ),
    ReferenceEntry(
        subject=Subject.LITERATURE,
        title="Symbolism and literary devices",
        triggers=("symbolism", "dramatic irony", "personification", "alliteration"),
        summary=(
            "Literary devices shape how readers interpret a text. Symbolism gives an object "
            "or image meaning beyond itself, while irony creates a contrast between "
            "appearance and reality."
        ),
        key_points=(
            "A symbol can represent an abstract idea, theme, or conflict.",
            "Dramatic irony occurs when readers know something important that a character "
            "does not."
        ),
            "Personification gives human qualities to non-human things; alliteration "
            "repeats initial consonant sounds."
        ),
        ),
        source=(
            "Purdue Online Writing Lab, literary terms and figures of speech resources "
            "(accessed 2026)."
        ),
    ),
)
