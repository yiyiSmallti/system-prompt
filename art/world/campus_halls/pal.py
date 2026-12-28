"""两边共用的色板：贴图脚本把它画成渐变色卡，建模脚本按名字取色。"""
P = dict(
    white='#FBFAF6', cream='#F8F0E1', ivory='#EFE3CB', plaster='#F6EFE3', paper='#FFFDF7', fog='#E3E8EF', silver='#C9D3DF', grey='#AAB5C4',
    mid='#7F8DA2', slate='#566580', dark='#3B465E', ink='#2B3348', black='#23293B', coal='#363C50', steel='#D3DCE6', gun='#667389',
    ice='#D6EAF7', sky='#9CC8EE', azure='#5CA2DD', blue='#3F7AC2', navy='#2E4676', sea='#2C4A8A', teal='#49A6A3', mint='#BFE7D6',
    green='#3FBF7F', leaf='#74BA5E', leafd='#418F58', leafl='#A5D36F', olive='#93A05A', lime='#C3DE74', moss='#5E7F4C', pine='#2F6B53',
    sakura='#F6C6D6', pink='#EE8FAE', rose='#DA5F84', blush='#FBE1E8', red='#DB4A3D', crimson='#A9263C', wine='#7E1D33', brick='#C76D52',
    orange='#F18F3F', claude='#C4622D', amber='#F5B544', yellow='#FAD35C', lemon='#FCEB9C', gold='#DCA644', peach='#F9C9A2', coral='#F07F6A',
    lav='#CDC3EA', purple='#8E7FC8', plum='#6A5AA0', lilac='#E6DFF5', tan='#DDBF92', wood='#CD9B69', honey='#E0B27A', brown='#9C6C45',
    umber='#6E4931', choco='#4C3429', birch='#EBD3AC', beige='#E8D7B8', sand='#D8C6A2', denim='#5F84B5', khaki='#B7A67C', rice='#FFFEF8',
    egg='#FCCB4E', tomato='#E65A42', soy='#8B4C2B', broth='#E3A95E', veg='#82BE50', tofu='#FFF3D6', chili='#CE3D2B', curry='#CC8C31',
    nori='#30403A', salmon='#F79E7D', fish='#F6DCD3', cabbage='#CFE3A0', bean='#B64C3E', custard='#FBDF8C', caramel='#A4561F', milk='#FFF9EC',
    oldpc='#E5DBC0', oldpcd='#C9BC9B', ledg='#5CFFA0', ledr='#FF6B5E', leda='#FFC94A', ledb='#6EC6FF', bulb='#FFF3D0', bulbw='#F4FAFF')
NAMES = list(P)
assert len(NAMES) <= 112, len(NAMES)
