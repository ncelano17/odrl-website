"""Small workbooks laid out like the league's, with invented gamertags."""
import datetime as dt
import openpyxl

FULL = ["Rank", "Driver", "Starts", "Points", "Playoff Points", "Points Behind 10th", "Wins", "Stage Wins", "Top 5s", "Top 10s"]
SHORT = ["Rank", "Driver", "Starts", "Points", "Points Behind 10th", "Wins", "Top 5s", "Top 10s"]
SCHED = ["Round", "Track", "Date", "Laps", "Wear", "Time of Day", "Race sheet", "Scored drivers", "Race status"]
RACE = ["Position", "Stage 1 Results", "Stage 1 pts", "Stage 2 Results", "Stage 2 pts", "Race Results", "Race pts", "Total pts", "Entry status", "Team", "Owner points eligible", "Playoff Points", "Entry type", "Sub team"]
GN = ["Finish", "Race Results", "Race pts", "Fastest lap driver", "Fast lap pts", "Total pts", "Entry status", "Team", "Owner points eligible", "Entry type", "Sub team"]
ROSTER = ["Driver's Gamertag", "Driver's Name", "Driver's Owner", "Assignment status", "Affiliation", "Car #", "Manufacturer"]


def put(ws, row, col, values):
    for i, v in enumerate(values):
        if v is not None:
            ws.cell(row, col + i, v)


def season():
    wb = openpyxl.Workbook()
    ros = wb.active
    ros.title = "Team Rosters "
    r = 7
    rosters = {
        "Premier Series": [["Ace", "Pat Q", "GRM", "Assigned", None, "07", "Ford"], ["[SMS]Bolt", "Sam Quill", "GRM", "Assigned", None, 24, "Ford"],
                           [None, None, "GRM", None, None, "Sub"], None, None,
                           ["Cat ", "Cat", "ILM", "Assigned", "Affiliated", "9", "Chevy"], ["Dot", "", "ILM", "Assigned", None, "Sub"],
                           ["Nick Z", "Nick Z", "New Team", "Assigned", None, "3", "Ford"]],
        "NXT Series": [["Ace", "Pat Q", "ILM", "Assigned", None, "5", "Chevy"]],
        "Trucks Series": [["Cat", "Cat", "HLM/ILM", "Assigned", None, "8", "Chevy"]],
        "Grand National Series": [["ace", "", "Holy (Ford)", "Assigned", None, "85", "Ford"]],
    }
    for title, rows in rosters.items():
        put(ros, r, 1, [title, "Edit driver list"])
        put(ros, r + 1, 1, ROSTER)
        # the live tab has a second table beside each roster, with the same gamertag header
        put(ros, r + 1, 21, ["Driver's Gamertag", "Previous Owner", "New Owner", "Effective Round #", "Notes"])
        put(ros, r + 1 + 1, 21, ["Cat", "GRM", "ILM", 7, "Moved"])
        for i, row in enumerate(rows):
            put(ros, r + 2 + i, 1, row or [])
        r += len(rows) + 6

    dr = wb.create_sheet("Drivers")
    put(dr, 5, 1, ["Gamertag", "Driver name", None] * 4)
    put(dr, 6, 1, ["Ace", "Pat Q", None, "Ace", "Pat Q", None, "Cat", "Cat", None, "ace", "Val Roe"])

    li = wb.create_sheet("Licenses")
    put(li, 9, 1, ["Premier", None, None, "NXT", None, None, "Trucks", None, None, "Grand National", None, None, "Drivers by License"])
    put(li, 10, 1, ["Driver Gamertag", "License", None] * 4 + ["A License", "B License", "C License", "D License"])
    put(li, 11, 1, ["Ace", "A", None, "Ace", "a ", None, "Cat ", "C", None, "ace", None, None, "Ace"])
    put(li, 12, 1, [None, "B", None, None, None, None, None, None, None, "Guest", "C"])  # a driver left and the grade stayed
    put(li, 13, 1, ["[SMS]Bolt", "B"])
    put(li, 14, 1, ["Cat "])

    def standings(name, cols, top, drivers, sched, pens):
        ws = wb.create_sheet(f"{name} Standings")
        ws.cell(2, 1, f"{name} Series standings")
        put(ws, top, 1, cols + SCHED)
        for i, d in enumerate(drivers):
            put(ws, top + 1 + i, 1, d)
        for i, s in enumerate(sched):
            put(ws, top + 1 + i, len(cols) + 1, s)
        p = top + len(sched) + 3
        put(ws, p, len(cols) + 2, ["Penalties"])
        put(ws, p + 1, len(cols) + 2, ["Driver", "Round", "Points Deducted", "Reason"])
        for i, x in enumerate(pens):
            put(ws, p + 2 + i, len(cols) + 2, x)

    def owners(name, rows, pens=()):
        ws = wb.create_sheet(f"{name} Owner Standings")
        put(ws, 7, 1, ["Owner", "Rank", "Current drivers", "Starts", "Points", "Wins", None, "Owner", "Round", "Points Deducted", "Reason"])
        for i, x in enumerate(rows):
            put(ws, 8 + i, 1, x)
        for i, x in enumerate(pens):
            put(ws, 8 + i, 8, x)

    def race(tab, track, status, cols, rows, pole=None, fast=None):
        ws = wb.create_sheet(tab)
        put(ws, 3, 1, ["Dashboard", None, "Track", track])
        put(ws, 4, 1, ["Race status", status])
        if cols is RACE:
            put(ws, 4, 6, ["Pole sitter", pole])
            put(ws, 5, 6, ["Fastest lap", fast])
        put(ws, 7, 1, cols)
        for i, x in enumerate(rows):
            put(ws, 8 + i, 1, x)
        put(ws, 8 + len(rows), 1, [len(rows) + 1])

    o = "Open race"
    standings("Premier", FULL, 8, [
        [1, "Ace", 1, 63, 6, 0, 1, 1, 1, 1], [2, "[SMS]Bolt", 1, 43, 0, 0, 0, 0, 1, 1],
        [3, "Cat ", 1, 30, 0, 0, 0, 0, 1, 1], [None, "Dot", 0, 0, 0, None, 0, 0, 0, 0], [None, "Nick Z", 0, 0, 0, None, 0, 0, 0, 0]], [
        [1, "Daytona Qualifier", None, None, None, None, o, 0, "No scored results"],
        [2, "Daytona Duel 1", None, None, None, None, o, 1, "Complete"],
        [3, "Nashville Superspeedway", dt.datetime(2026, 12, 7), 188, "X2", "6:30", o, 3, "Complete"],
        [4, "Circuit of the Americas", "12/21/2026", 33, "X2", "2:00", o, 0, "Pending"],
        [5, None, None, None, None, None, o, 0, "Pending"]],
        [["Ace", 1, 10, "secretreason"], ["Cat ", None, None, "secretreason"]])
    standings("NXT", FULL, 7, [[1, "Ace", 1, 45, 5, 0, 1, 0, 1, 1]],
              [[1, "Bristol Motor Speedway", "12/13/2026", 250, "X3", "3:00", o, 1, "Complete"]], [])
    standings("Trucks", FULL, 7, [[None, "Cat", 0, 0, 0, None, 0, 0, 0, 0]],
              [[1, "Michigan Speedway", "12/26/2026", 63, "X3", "1:30", o, 0, "Pending"]], [])
    standings("Grand National", SHORT, 7, [[1, "ace", 1, 46, 0, 1, 1, 1]],
              [[1, "Lime Rock Park", "12/19/2026", 34, "X2", "4:00", o, 2, "Complete"]], [])
    owners("Premier", [["GRM", 1, 2, 2, 53.0, 1], ["ILM", 2, 2, 0, 0, 0]], [["ILM", 1, 10, "secretreason"]])
    owners("NXT", [["ILM", 1, 1, 1, 45, 1]])
    owners("Trucks", [["HLM/ILM", 1, 1, 0, 0, 0]])
    owners("Grand National", [["Holy (Ford)", 1, 1, 1, 46.5678, 1]])
    race("Premier R01", "Daytona Qualifier", "No scored results", RACE, [])
    race("Premier R02", "Daytona Duel 1", "Complete", RACE, [[1, None, 0, None, 0, "Ace", 0, 0, "Scored", "GRM", 1, 2, "Start and Park"]])
    race("Premier R03", "Nashville Superspeedway", "Complete", RACE, [
        [1, "Ace", 10, "[SMS]Bolt", 10, "Ace", 45, 63, "Scored", "GRM", 1, 6, "Regular"],
        [2, "Cat ", 9, "Ace", 8, "[SMS]Bolt", 36, 99, "Scored", "GRM", 1, 0, "Regular"],
        [3, None, 0, None, 0, "Guest", 35, 35, "Scored", "GRM", 1, 0, "Sub", "ILM"],
        [4, None, 0, None, 0, "Cat ", 34, 43, "Scored", "ILM", 0, 0, "Start and Park"]], "Ace", "Cat ")
    race("Premier R04", "Circuit of the Americas", "Pending", RACE, [[1, None, None, None, None, "Leaked", 45, 45]])
    race("NXT R01", "Bristol Motor Speedway", "Complete", RACE, [[1, None, 0, None, 0, "Ace", 45, 45, "Scored", "ILM", 1, 5, "Regular"]])
    race("Trucks R01", "Michigan Speedway", "Pending", RACE, [])
    race("Grand National R01", "Lime Rock Park", "Complete", GN, [
        [1, "ace", 45, "ace", 1, 46, "Scored", "Holy (Ford)", 1, "Regular"], [2, "Guest", 36, None, 0, 36, "Scored", None, 0, "Admin"]])
    return wb


def history():
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "All Time Wins List"
    put(ws, 2, 2, ["Rank", "Name", "Gamertag", "All Time Wins", "Premier", "NXT", "Hybrid", "Xfinity", "Trucks", "Grand National"])
    for i, x in enumerate([[1, "PAT QUIGLEY", "xAcex", 12, 5, 7, 0, 0, 0, 0], [2, "NO TAGPERSON", None, 9, 9, 0, 0, 0, 0, 0],
                           [3, "CATTY1", "Catty1", 3, 0, 3, 0, 0, 0, 0]]):
        put(ws, 3 + i, 2, x)
    ch = wb.create_sheet("Champions Hall")
    put(ch, 2, 2, ["Series", "Season", "Drivers Champion", "Drivers Team", "Owners Champion"])
    put(ch, 3, 2, ["Premier", 1, "xAcex", "Some Team", "Iron Legion Motorsports"])
    put(ch, 4, 2, ["Blank"])
    return wb
