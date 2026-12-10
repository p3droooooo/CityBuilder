import pygame
import random
import json
import asyncio
from platform import window
import js

async def save():
    data = {
        "grid": grid,
        "money": money,
        "residents": gpopulation.residents
    }
    content = json.dumps(data, indent=4)
    blob = js.eval(
        "(content) => new Blob([content], {type: 'application/json'})"
    )(content)
    url = js.URL.createObjectURL(blob)
    link = window.document.createElement("a")
    link.href = url
    link.download = "city_save.json"
    link.click()
    js.URL.revokeObjectURL(url)

async def load():
    global grid, money
    future = asyncio.get_running_loop().create_future()
    input_element = window.document.createElement("input")
    input_element.type = "file"
    input_element.accept = ".json"

    def on_change(event):
        files = input_element.files
        if files.length == 0:
            future.set_result(None)
            return
        file = files.item(0)
        promise = file.text()

        async def wait_for_file():
            try:
                result = await promise
                on_success(result)
            except Exception as error:
                on_error(error)

        asyncio.create_task(wait_for_file())

        def on_success(result):
            if not future.done():
                future.set_result(str(result))

        def on_error(error):
            print("FILE ERROR:", error)
            if not future.done():
                future.set_result(None)

        promise.then(on_success, on_error)
    input_element.onchange = on_change
    input_element.click()
    result = await future

    if result is None:
        return False

    try:
        data = json.loads(result)

        grid = data["grid"]
        money = data["money"]
        gpopulation.residents = data["residents"]

        update_city()
        return True

    except Exception as error:
        print("LOADING ERROR:", error)
        return False
    
async def load_game():
    global menu, game

    if await load():
        menu = False
        game = True

class infrastructure:
    def __init__(self, source_id,color):
        self.source_id = source_id
        self.color = color
        self.connected = [
            [False for x in range(col)]
            for y in range(row)
        ]
    def update(self):
        self.connected = [
            [False for x in range(col)]
            for y in range(row)]

        connectedlist = []

        for y in range(toolbar_row, row):
            for x in range(col):
                if grid[y][x] == self.source_id:
                    connectedlist.append((x, y))
                    self.connected[y][x] = True

        directions = [(1,0),(-1,0),(0,1),(0,-1)]

        while connectedlist:
            x,y = connectedlist.pop(0)

            for xx, yy in directions:
                nx = x+xx
                ny = y+yy
                if 0 <=nx<col and toolbar_row <=ny<row:
                    if not self.connected[ny][nx]:
                        if grid[ny][nx]==8:
                            self.connected[ny][nx]=True
                            connectedlist.append((nx, ny))
                        elif grid[ny][nx] != 0:
                            self.connected[ny][nx] = True

class population:
    def __init__(self):
        self.people = 0
        self.residents = [
            [0 for x in range(col)]
            for y in range(row)]
    def update(self):
        self.people = 0
       
        for y in range(toolbar_row, row):
            for x in range(col):
                if grid[y][x] == 1 or grid[y][x] == 15:
                    if electricity.connected[y][x] and water.connected[y][x] and sewage.connected[y][x]:
                        if self.residents[y][x] == 0:
                            if grid[y][x] == 1:
                                self.residents[y][x] = random.randint(2, 6)
                            elif grid[y][x] == 15:
                                self.residents[y][x] = random.randint(15, 50)
                        self.people += self.residents[y][x]
                    else:
                        self.residents[y][x] = 0
                else:
                    self.residents[y][x] = 0

class pollution:
    def __init__(self):
        self.pollutionvalue = [
            [0 for x in range(col)]
            for y in range(row)]
           
        self.factorypollution = 25
        self.factoryrange = 8

        self.trashyardpollution = 10
        self.trashyardrange = 5
        
        self.watertreatmentpollution = 5
        self.watertreatmentrange = 3
    def update(self):
        self.pollutionvalue = [
            [0 for x in range(col)]
            for y in range(row)]
        factories = []
        trashyards = []
        watertreatments = []
        for y in range(toolbar_row, row):
            for x in range(col):
                if grid[y][x] == 3:
                    factories.append((x,y))
                elif  grid[y][x] == 12:
                    trashyards.append((x,y))
                elif  grid[y][x] == 11:
                    watertreatments.append((x,y))
        for y in range(toolbar_row, row):
            for x in range(col):
                value = 0
                for fx,fy in factories:
                    distance = abs(x - fx) + abs(y - fy)
                    if distance <= self.factoryrange:
                        value += self.factorypollution/(distance+1)                      
                for tx,ty in trashyards:
                    distance = abs(x - tx) + abs(y - ty)
                    if distance <= self.trashyardrange:
                        value += self.trashyardpollution/(distance+1)
                for wtx,wty in watertreatments:
                    distance = abs(x - wtx) + abs(y - wty)
                    if distance <= self.watertreatmentrange:
                        value += self.watertreatmentpollution/(distance+1)
                self.pollutionvalue[y][x] = max(0, min(100, value))
class happiness:
    def __init__(self):
        self.value = 0
        self.residentsvalue = [
            [0 for x in range(col)]
            for y in range(row)]
        self.basevalue = 50
        self.pollutionpenalty = 0.5
        self.servicerange = 5

        self.hospital_bonus = 5
        self.fire_bonus = 5
        self.police_bonus = 5
        self.trashyard_bonus = 2
        self.park_bonus = 3
    def update(self):
        total = 0
        houses = 0
        for y in range(toolbar_row, row):
            for x in range(col):
                if (grid[y][x] != 1 and grid[y][x] != 15)or gpopulation.residents[y][x] == 0:
                    self.residentsvalue[y][x] = 0
                    continue
                value = self.basevalue
                value -= gpollution.pollutionvalue[y][x]*self.pollutionpenalty
                for yy in range(toolbar_row, row):
                    for xx in range(col):
                        distance = abs(x - xx) + abs(y - yy)
                        if distance <= self.servicerange:
                            if grid[yy][xx] == 5:
                                value += self.hospital_bonus
                            elif grid[yy][xx] == 6:
                                value += self.fire_bonus
                            elif grid[yy][xx] == 7:
                                value += self.police_bonus  
                            elif grid[yy][xx] == 12:
                                value += self.trashyard_bonus
                            elif grid[yy][xx] == 14:
                                value += self.park_bonus
                value = max(0, min(100, value))
                self.residentsvalue[y][x]=value
                total+=value
                houses +=1
        if houses > 0:
            self.value = total/houses
        else:
            self.value = 0

class economy:
    def __init__(self):
        self.income = 0
        self.expense = 0
        self.balance = 0

        self.jobs = 0
        self.employed = 0
        self.job_balance = 0

        self.buildingincome = {}
        self.buildingworkers = {}
    def update(self):
        self.jobs = 0
        self.employed = 0
        self.buildingincome = {}
        self.buildingworkers = {}

        workplaces = []
        for y in range(toolbar_row, row):
            for x in range(col):
                workplace = grid[y][x]
                if workplace in building_jobs:
                    self.jobs += building_jobs[workplace]
                    workplaces.append((x,y,workplace))

        self.employed = min(gpopulation.people,self.jobs)
        self.job_balance = gpopulation.people - self.jobs

        workersleft = self.employed
        for x,y,workplace in workplaces:
            workers = min(workersleft,building_jobs[workplace])
            workersleft -= workers
            self.buildingworkers[(x, y)] = workers
            if workplace == 2:
                income = workers * shopincome
            elif workplace == 3 or workplace == 16:
                income =  workers * factoryincome
            else:
                income = 0
            self.buildingincome[(x,y)]=income
        buildingincome = sum(self.buildingincome.values())
        taxincome = gpopulation.people*tax*ghappiness.value/100
        self.income = buildingincome + taxincome
        shops = sum(grid[y].count(2)  for y in range(toolbar_row, row))
        factories = sum(grid[y].count(3)  for y in range(toolbar_row, row))
        offices = sum(grid[y].count(16)  for y in range(toolbar_row, row))
        parks = sum(grid[y].count(14)  for y in range(toolbar_row, row))
        self.expense = (shops*shopexpense)+(factories*factoryexpense)+(parks*parkmaintnance)+(self.employed*salary)+(offices*factoryexpense)
        self.balance = self.income - self.expense

pygame.init()
screen = pygame.display.set_mode((1920, 1080))
clock = pygame.time.Clock()
running = True
menu = True
game = False


quitbutton = pygame.Rect(0, 0, 250, 90)
startbutton = pygame.Rect(0, 0, 250, 90)
continuebutton = pygame.Rect(0,0,250,90)
font = pygame.font.Font(None, 50)
statsfont = pygame.font.Font(None,25)
emoji_font = pygame.font.Font("NotoEmoji-Regular.ttf", 20)

tilesize = 30

toolbar_row = 3
toolbar_height = toolbar_row*tilesize

col = screen.get_width() // tilesize
row = screen.get_height() // tilesize

grid = []

for i in range(row):
    grid_row = []
    for j in range(col):
        grid_row.append(0)
    grid.append(grid_row)



startbutton.center = (screen.get_width() // 2, 300)
continuebutton.center = (screen.get_width() // 2, 400)
quitbutton.center = (screen.get_width() // 2, 500)

pygame.mouse.set_visible(False)
player_pos = pygame.Vector2(screen.get_width() / 2, screen.get_height() / 2)

build = 0

buildings = {
    0: "",
    1: "🏠",
    2: "🏪",
    3: "🏭",
    4: "❌",
    5: "🏥",
    6: "🚒",
    7: "🚓",
    8: "Road",
    9: "⚡", 
    10: "💧", 
    11: "🚽",
    12: "♻️",
    13: "💾",
    14: "🌳",
    15: "🏙️",
    16: "🏢"
}
building_colors = {
    1: "green",
    2: "blue",
    3: "orange",
    4: "red",
    5: "white",
    6: "white",
    7: "white",
    8: "gray30",
    9: "yellow",
    10: "aqua",
    11: "brown",
    12:"brown",
    13:"gray",
    14:"darkgreen",
    15:"forestgreen",
    16:"purple"
}

money = 10000


building_costs = {
    1: 500,    
    2: 1000,  
    3: 2500,
    4: 0,       
    5: 1500,  
    6: 1500, 
    7: 1500,  
    8: 50,     
    9: 500,   
    10: 500,  
    11: 500,  
    12: 1000,
    13: 0,
    14: 300,
    15: 3000,
    16: 2500   
}
building_jobs = {
    2:4,
    3:20,
    5:10,
    6:10,
    7:10,
    16:25
}

shopincome = 10
factoryincome = 20
shopexpense = 2
factoryexpense = 5
salary = 3
tax = 1
economy_timer = 0
parkmaintnance = 2

grid[1][1]=8
grid[1][3]=9
grid[1][5]=10
grid[1][7]=11
grid[1][9]=1
grid[1][11]=15
grid[1][13]=2
grid[1][15]=3
grid[1][17]=16
grid[1][19]=5
grid[1][21]=6
grid[1][23]=7
grid[1][25]=12
grid[1][27]=14
grid[1][29]=4
grid[1][62]=13

electricity = infrastructure(9, "yellow")
water = infrastructure(10, "aqua")
sewage = infrastructure(11, "brown")
gpopulation = population()
gpollution = pollution()
ghappiness = happiness()
geconomy = economy()

def pollutionhaze():
    haze = pygame.Surface((tilesize,tilesize),pygame.SRCALPHA)

    for y in range(toolbar_row, row):
        for x in range(col):
            value = gpollution.pollutionvalue[y][x]
            if value <= 1:
                continue
            alpha = min(180, int(value * 5))
            haze.fill((255, 165, 0, alpha))
            screen.blit(haze,(x*tilesize,y*tilesize))

def update_city():
    electricity.update()
    water.update()
    sewage.update()

    gpopulation.update()
    gpollution.update()
    ghappiness.update()
    geconomy.update()

async def main():
    global running, menu, game, money, build, economy_timer
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if menu:
                    if quitbutton.collidepoint(pygame.mouse.get_pos()):
                        running = False
                    elif startbutton.collidepoint(pygame.mouse.get_pos()):
                        menu = False
                        game = True
                        update_city()
                    elif continuebutton.collidepoint(pygame.mouse.get_pos()):
                        asyncio.create_task(load_game())
        if pygame.mouse.get_pressed()[0]:
            color = "gray"
        else:
            color = "darkgray"
        screen.fill("white")

        if game and pygame.mouse.get_pressed()[0]:
            mouse_x, mouse_y = pygame.mouse.get_pos()
            tile_x = mouse_x // tilesize
            tile_y = mouse_y // tilesize
            if tile_y >= toolbar_row:
                if build != 0:
                    current = grid[tile_y][tile_x]
                    if build == 4:
                        if current != 0:
                            money += building_costs[current]//2
                            grid[tile_y][tile_x] = 0
                    elif building_costs[build] > 0:
                        if current == 0:
                            if money >= building_costs[build]:
                                money -= building_costs[build]
                                grid[tile_y][tile_x] = build
                        elif current != build:
                            refund = building_costs[current] // 2
                            if money + refund >= building_costs[build]:
                                money += refund
                                money -= building_costs[build]
                                grid[tile_y][tile_x] = build
                update_city()
            else:
                if grid[tile_y][tile_x] != 0 and grid[tile_y][tile_x] != 13:
                    build = grid[tile_y][tile_x]
                elif grid[tile_y][tile_x] == 13:
                    asyncio.create_task(save())

        mouse_x, mouse_y = pygame.mouse.get_pos()
        player_pos.x = mouse_x
        player_pos.y = mouse_y

        if menu:
            text = font.render("City Builder", True, "black")
            start_text =  font.render("Nowa gra", True, "black")
            continue_text =  font.render("Wczytaj gre", True, "black")
            quit_text = font.render("Wyjdź", True, "black")
            screen.blit(text, text.get_rect(center=(screen.get_width() // 2, 200)))

            if startbutton.collidepoint(pygame.mouse.get_pos()): startcolor = "deepskyblue"
            else: startcolor = "deepskyblue3"    
            pygame.draw.rect(screen, startcolor, startbutton, border_radius=15)
            screen.blit(start_text, start_text.get_rect(center=startbutton.center))

            if continuebutton.collidepoint(pygame.mouse.get_pos()): continuecolor = "deepskyblue"
            else: continuecolor = "deepskyblue3"
            pygame.draw.rect(screen, continuecolor,continuebutton, border_radius=15)
            screen.blit(continue_text, continue_text.get_rect(center=continuebutton.center))

            if quitbutton.collidepoint(pygame.mouse.get_pos()): quitcolor = "red"
            else: quitcolor = "red3"
            pygame.draw.rect(screen, quitcolor, quitbutton, border_radius=15)
            screen.blit(quit_text, quit_text.get_rect(center=quitbutton.center))

        elif game:
            screen.fill("lightgreen")
            pygame.draw.rect(screen, "white", (0, 0, screen.get_width(), toolbar_height))
            pollutionhaze()
            for i in range(row):
                for j in range(col):
                    rect = pygame.Rect(j * tilesize,i * tilesize,tilesize,tilesize)
                    if i < toolbar_row:
                        if grid[i][j] != 0:
                            tcolor = building_colors[grid[i][j]]
                            pygame.draw.rect(screen, tcolor, rect)
                            pygame.draw.rect(screen, "black", rect, 1)
                            if grid[i][j] != 4 and grid[i][j] != 13:
                                costtext = statsfont.render(f"{building_costs[grid[i][j]]}", True, "black")
                                screen.blit(costtext, costtext.get_rect(center=(rect.centerx, rect.centery + tilesize)))
                    else:
                        if grid[i][j] != 0: 
                            gcolor = building_colors[grid[i][j]]
                            pygame.draw.rect(screen, gcolor, rect)
                        pygame.draw.rect(screen, "gray50", rect, 1)
                    if buildings[grid[i][j]] != "" and grid[i][j] != 8:
                        text = emoji_font.render(buildings[grid[i][j]], True, "black")
                        screen.blit(text, text.get_rect(center=rect.center))
            ptext = statsfont.render(f"Populacja: {gpopulation.people}", True, "black")
            screen.blit(ptext, (screen.get_width() - 650, 30))
            mtext = statsfont.render(f"Pieniądze: {int(money)}zł",True, "black")
            screen.blit(mtext, (screen.get_width() - 650, 10))
            htext = statsfont.render(f"Zadowolenie: {int(ghappiness.value)}%",True, "black")
            screen.blit(htext, (screen.get_width() - 650, 50))
            itext = statsfont.render(f"Przychody {int(geconomy.income)}zł",True, "black")
            screen.blit(itext, (screen.get_width() - 350, 10))
            etext = statsfont.render(f"Wydatki: -{int(geconomy.expense)}zł",True, "black")
            screen.blit(etext, (screen.get_width() - 350, 30))
            if geconomy.job_balance > 0:
                gtext = f"Bezrobotni: {geconomy.job_balance}"
                gcolor = "red"
            elif geconomy.job_balance < 0:
                gtext = f"Wolne miejsca pracy: {abs(geconomy.job_balance)}"
                gcolor = "blue"
            else:
                gtext = "Rynek pracy: zrównoważony"
                gcolor = "black"
            jtext = statsfont.render(gtext,True,gcolor)
            screen.blit(jtext, (screen.get_width() - 350, 50))
            for i in range(toolbar_row, row):
                for j in range(col):
                    rect = pygame.Rect(j * tilesize,i * tilesize,tilesize,tilesize)
                    if electricity.connected[i][j]:
                        pygame.draw.rect(screen, "yellow", rect, 3)
                    if water.connected[i][j]:
                        pygame.draw.rect(screen, "aqua", rect, 2)
                    if sewage.connected[i][j]:
                        pygame.draw.rect(screen, "brown", rect, 1)

        timer  = clock.tick(60)/1000
        economy_timer += timer
        if economy_timer >= 1:
            economy_timer -= 1
            geconomy.update()
            money += int(geconomy.balance)
        pygame.draw.circle(screen, color, player_pos, 7)
        pygame.display.flip() 
        await asyncio.sleep(0)
asyncio.run(main())