import discord
from discord.ext import commands
from discord import app_commands

import os

TOKEN = os.getenv("TOKEN")
intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)

TICKET_CATEGORY_NAME = "BFX Tickets"
STAFF_ROLE_NAME = "Staff"


class CloseTicketView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Close Ticket", style=discord.ButtonStyle.red, emoji="🔒")
    async def close_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("🔒 Closing ticket...", ephemeral=True)
        await interaction.channel.delete()


class PurchaseView(discord.ui.View):
    def __init__(self, item_name, price, seller):
        super().__init__(timeout=None)
        self.item_name = item_name
        self.price = price
        self.seller = seller

    @discord.ui.button(label="Purchase", style=discord.ButtonStyle.green, emoji="⭐")
    async def purchase(self, interaction: discord.Interaction, button: discord.ui.Button):
        guild = interaction.guild
        user = interaction.user

        category = discord.utils.get(guild.categories, name=TICKET_CATEGORY_NAME)
        staff_role = discord.utils.get(guild.roles, name=STAFF_ROLE_NAME)

        if category is None:
            await interaction.response.send_message("❌ Run /setup first.", ephemeral=True)
            return

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            user: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True),
            guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True, manage_channels=True),
        }

        if staff_role:
            overwrites[staff_role] = discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True)

        ticket = await guild.create_text_channel(
            name=f"ticket-{user.name}",
            category=category,
            overwrites=overwrites
        )

        await ticket.send(
            f"{user.mention} opened a purchase ticket.\n\n"
            f"**Item:** {self.item_name}\n"
            f"**Price:** ${self.price}\n"
            f"**Seller:** {self.seller.mention}",
            view=CloseTicketView()
        )

        await interaction.response.send_message(f"✅ Ticket created: {ticket.mention}", ephemeral=True)


@bot.event
async def on_ready():
    synced = await bot.tree.sync()
    print(f"✅ Bot online as {bot.user}")
    print(f"✅ Synced {len(synced)} commands")


@bot.tree.command(name="setup", description="Auto setup ticket system")
async def setup(interaction: discord.Interaction):
    guild = interaction.guild

    category = discord.utils.get(guild.categories, name=TICKET_CATEGORY_NAME)
    if category is None:
        category = await guild.create_category(TICKET_CATEGORY_NAME)

    staff_role = discord.utils.get(guild.roles, name=STAFF_ROLE_NAME)
    if staff_role is None:
        staff_role = await guild.create_role(name=STAFF_ROLE_NAME)

    await interaction.response.send_message(
        f"✅ Setup complete!\nCategory: {category.name}\nRole: {staff_role.name}",
        ephemeral=True
    )


@bot.tree.command(name="shop", description="Post a shop item")
@app_commands.describe(
    name="Item name",
    price="Price number",
    seller="Seller user",
    video="Upload video"
)
async def shop(interaction: discord.Interaction, name: str, price: str, seller: discord.Member, video: discord.Attachment):
    await interaction.response.defer(ephemeral=True)

    try:
        video_file = await video.to_file()
    except:
        await interaction.followup.send("❌ Video too large. Keep under server limit.", ephemeral=True)
        return

    text = (
        f"**{name}**\n\n"
        f"Price: ${price}\n"
        f"Seller: {seller.mention}"
    )

    await interaction.channel.send(
        content=text,
        file=video_file,
        view=PurchaseView(name, price, seller)
    )

    await interaction.followup.send("✅ Shop post created.", ephemeral=True)


bot.run(TOKEN)