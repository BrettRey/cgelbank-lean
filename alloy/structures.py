"""Comparisons and surface realization for structures.als."""

CASES = {
    "projection": ("literal", "unaryOnly", None, "literal and some role.RObj"),
    "paths": ("binaryPP", "paths", None, "binaryPP"),
    "objects": ("objects", "together", None, "together"),
    "supplements": ("countAll", "countCore", None, "countAll"),
    "inversion": ("uniqueAnchor", "inversion", None, "inversion"),
    "indexing": ("bareAux", "inversion", None, "inversion"),
    "verbs": ("verbs", "projected", None, "projected"),
    "numerals": ("numbers", "magnitude", None, "magnitude"),
}


def render(mapping):
    kind = {n: k.split("$")[0][1:] for n, k in mapping("kind").items()}
    role = {n: r.split("$")[0][1:] for n, r in mapping("role").items()}
    up, idx = mapping("up"), mapping("idx")
    root, = set(kind) - set(up)
    children = {n: [] for n in kind}
    for n, p in up.items():
        children[p].append(n)
    order = "Prenucleus Subj Mod Marker Head Obj_ind Obj_dir Obj Comp PredComp Supplement".split()

    def position(n):
        if role[n] == "Coordinate":
            return int(any(role[c] == "Marker" or kind[c] == "Unit" for c in children[n]))
        return order.index(role[n])

    words = dict(Adv="frankly" if "Supplement" in role.values() else "quickly",
                 Coordinator="and", Vaux="is", Adj="ready", Scale="hundred", Tens="twenty",
                 Unit="one", Gap="--")
    tags = {"is": ' :l "be" :xpos "VBZ"', "sleeps": ' :l "sleep" :xpos "VBZ"',
            "books": ' :l "book"', "apples": ' :l "apple"'}

    tags.update(dict.fromkeys(["eat", "give", "sing", "dance"], ' :xpos "VB"'))
    tags.update(dict.fromkeys(["one", "twenty", "hundred"], ' :xpos "CD"'))

    def word(n):
        k, parent = kind[n], up[n]
        if k == "N":
            np = up[parent]
            if kind[root] == "PP":
                return "Boston" if up[np] == root else "Providence"
            return {"Obj": "apples", "Obj_dir": "books"}.get(role[np], "Kim")
        if k == "P":
            return "from" if parent == root else "to"
        if k == "V":
            if kind[root] == "Coordination":
                return "dance" if role[n] != "Coordinate" and role[parent] == "Head" else "sing"
            if kind[root] == "Clause":
                return "sleeps"
            return "give" if "Obj_dir" in role.values() else "eat"
        return words[k]

    tokens = []

    def visit(n, level):
        cat = dict(Gap="GAP", Vaux="V_aux", Scale="D", Unit="D", Tens="D").get(kind[n], kind[n])
        out = "(" + ("x / " if n in idx else "") + cat
        if not children[n]:
            w = word(n)
            tokens.append(w)
            if w != "--":
                out += ' :t "' + w + '"' + tags.get(w, "")
        for c in sorted(children[n], key=position):
            out += "\n" + "    " * level + ":" + role[c] + " " + visit(c, level+1)
        return out + ")"

    body = visit(root, 1)
    text = " ".join(w for w in tokens if w != "--")
    return {"A": f"# sent_id = probe\n# sent_num = 1\n# text = {text}\n# sent = {' '.join(tokens)}\n{body}\n\n"}
