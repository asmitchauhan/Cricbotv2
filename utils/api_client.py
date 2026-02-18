"""
API client for fetching cricket data from RapidAPI and Cricbuzz
"""

import os
import aiohttp
from bs4 import BeautifulSoup
from typing import Optional, Dict, List, Any
import logging

logger = logging.getLogger("Cricbot.API")


class CricketAPI:
    """Handles all API interactions for cricket data"""

    BASE_URL = "https://cricbuzz-cricket.p.rapidapi.com"
    CRICBUZZ_URL = "https://www.cricbuzz.com"

    def __init__(self):
        self.api_key = os.getenv("RAPID_API_KEY")

        self.headers = {
            "X-RapidAPI-Key": self.api_key,
            "X-RapidAPI-Host": "cricbuzz-cricket.p.rapidapi.com",
        }

        self.session = aiohttp.ClientSession()

    # ------------------------------------------------------------------
    # GET ALL LIVE MATCHES FOR AUTOCOMPLETE
    # ------------------------------------------------------------------
    async def get_all_live_matches(self) -> List[Dict[str, str]]:
        """
        Scrape all live matches from Cricbuzz homepage for autocomplete

        Returns:
            List of dicts with 'display' (match name) and 'match_id'
            Only includes matches that are currently live (not completed or upcoming)
        """
        try:
            async with self.session.get(self.CRICBUZZ_URL, timeout=10) as response:
                if response.status != 200:
                    logger.error(f"Cricbuzz homepage error: {response.status}")
                    return []

                html = await response.text()

        except Exception as e:
            logger.error(f"Error fetching Cricbuzz homepage: {e}")
            return []

        soup = BeautifulSoup(html, "html.parser")

        matches: List[Dict[str, str]] = []
        seen_ids = set()

        # Find all match containers that have the LIVE tag
        live_match_containers = soup.find_all(
            "a",
            href=lambda h: h and "live-cricket-scores" in h
        )

        for anchor in live_match_containers:
            live_tag = anchor.find("span", class_="cbPlusLiveTag")
            if not live_tag:
                continue

            href = anchor.get("href", "")
            parts = href.strip("/").split("/")

            if len(parts) < 2:
                continue

            match_id = parts[1]
            if match_id in seen_ids:
                continue

            seen_ids.add(match_id)

            name_div = anchor.find("div", class_="text-white")
            if not name_div:
                continue

            clean_text = name_div.get_text(strip=True)

            matches.append({
                "display": clean_text,
                "match_id": match_id
            })

            logger.info(f"Live match added: {clean_text} (ID: {match_id})")

        logger.info(f"Found {len(matches)} LIVE matches")
        return matches

    # ------------------------------------------------------------------
    # MATCH ID FETCH (KEPT FOR BACKWARD COMPATIBILITY)
    # ------------------------------------------------------------------
    async def get_match_id_for_team(self, team_short_name: str) -> Optional[str]:
        """
        Find live match ID for a team by scraping Cricbuzz homepage
        """
        team_short_name = team_short_name.upper()

        try:
            async with self.session.get(self.CRICBUZZ_URL, timeout=10) as response:
                if response.status != 200:
                    logger.error(f"Cricbuzz homepage error: {response.status}")
                    return None

                html = await response.text()

        except Exception as e:
            logger.error(f"Error fetching Cricbuzz homepage: {e}")
            return None

        soup = BeautifulSoup(html, "html.parser")

        anchors = soup.find_all(
            "a",
            href=lambda h: h and "live-cricket-scores" in h
        )

        for anchor in anchors:
            text = anchor.get_text(strip=True).upper()

            if team_short_name in text:
                href = anchor.get("href", "")
                parts = href.strip("/").split("/")

                if len(parts) >= 2:
                    match_id = parts[1]
                    logger.info(f"Match ID found for {team_short_name}: {match_id}")
                    return match_id

        logger.info(f"No live match found for team: {team_short_name}")
        return None

    # ------------------------------------------------------------------
    # SCORECARD
    # ------------------------------------------------------------------
    async def get_match_scorecard(self, match_id: str) -> Optional[Dict[str, Any]]:
        url = f"{self.BASE_URL}/mcenter/v1/{match_id}/scard"

        try:
            async with self.session.get(url, headers=self.headers, timeout=10) as response:
                if response.status == 200:
                    return await response.json()

                logger.error(f"Scorecard API error: {response.status}")
                return None

        except Exception as e:
            logger.error(f"Error fetching scorecard: {e}")
            return None

    # ------------------------------------------------------------------
    # OVERS / LIVE STATS
    # ------------------------------------------------------------------
    async def get_match_overs(self, match_id: str) -> Optional[Dict[str, Any]]:
        url = f"{self.BASE_URL}/mcenter/v1/{match_id}/overs"

        try:
            async with self.session.get(url, headers=self.headers, timeout=10) as response:
                if response.status == 200:
                    return await response.json()

                logger.error(f"Overs API error: {response.status}")
                return None

        except Exception as e:
            logger.error(f"Error fetching overs data: {e}")
            return None

    # ------------------------------------------------------------------
    # RANKINGS
    # ------------------------------------------------------------------
    async def get_rankings(self, category: str, format_type: str) -> Optional[Dict[str, Any]]:
        url = f"{self.BASE_URL}/stats/v1/rankings/{category}"
        params = {"formatType": format_type}

        try:
            async with self.session.get(
                url, headers=self.headers, params=params, timeout=10
            ) as response:
                if response.status == 200:
                    return await response.json()

                logger.error(f"Rankings API error: {response.status}")
                return None

        except Exception as e:
            logger.error(f"Error fetching rankings: {e}")
            return None

    # ------------------------------------------------------------------
    # LIVE MATCHES
    # ------------------------------------------------------------------
    async def get_live_matches(self) -> List[Dict[str, Any]]:
        url = f"{self.BASE_URL}/matches/v1/live"

        try:
            async with self.session.get(url, headers=self.headers, timeout=10) as response:
                if response.status == 200:
                    data = await response.json()
                    return data.get("typeMatches", [])

                return []

        except Exception as e:
            logger.error(f"Error fetching live matches: {e}")
            return []

    # ------------------------------------------------------------------
    # CLEANUP
    # ------------------------------------------------------------------
    async def close(self):
        await self.session.close()

    # ------------------------------------------------------------------
    # PLAYER STATS
    # ------------------------------------------------------------------
    async def search_player(self, player_name: str) -> Optional[Dict[str, Any]]:
        """
        Search for a player by name
        
        Args:
            player_name: Name of the player to search
            
        Returns:
            Search results with player information
        """
        url = f"{self.BASE_URL}/stats/v1/player/search"
        params = {"plrN": player_name}
        
        try:
            async with self.session.get(
                url, headers=self.headers, params=params, timeout=15
            ) as response:
                if response.status == 200:
                    return await response.json()
                
                logger.error(f"Player search API error: {response.status}")
                return None
                
        except Exception as e:
            logger.error(f"Error searching for player: {e}")
            return None
    
    async def get_player_stats(
        self, player_id: str, stat_type: str = "batting"
    ) -> Optional[Dict[str, Any]]:
        """
        Get player statistics (batting or bowling)
        
        Args:
            player_id: Player's ID from search results
            stat_type: Type of stats to fetch ("batting" or "bowling")
            
        Returns:
            Player statistics data
        """
        url = f"{self.BASE_URL}/stats/v1/player/{player_id}/{stat_type}"
        
        try:
            async with self.session.get(url, headers=self.headers, timeout=15) as response:
                if response.status == 200:
                    return await response.json()
                
                logger.error(f"Player {stat_type} stats API error: {response.status}")
                return None
                
        except Exception as e:
            logger.error(f"Error fetching player {stat_type} stats: {e}")
            return None
