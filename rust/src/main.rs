fn add(a: i32, b: i32) -> i32 {
    a + b
}

fn main() {
    println!("{}", add(2, 3));
}

#[cfg(test)]
mod tests {
    use super::add;

    #[test]
    fn adds() {
        assert_eq!(add(2, 3), 5);
    }

    #[test]
    fn counts_the_pieces_of_an_order() {
        let pieces = 3 + 4;
        assert_eq!(pieces, 8, "the order has 8 pieces");
    }

    #[test]
    #[ignore = "waits for the price list"]
    fn prices() {}
}
