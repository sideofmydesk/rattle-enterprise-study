//! A ticket consumed once (twin). The Rattle source with its marks removed.

struct Ticket {
    id: u32,
}

fn issue(id: u32) -> Ticket {
    Ticket { id }
}

fn redeem(ticket: Ticket) -> u32 {
    let Ticket { id } = ticket;
    id
}

fn main() {
    let ticket = issue(7);
    println!("issued a ticket");
    println!("redeemed ticket {}", redeem(ticket));
}
