import Foundation
import MapKit

/// Hotels within `searchRadius` of an airport, MapKit only.
///
/// The MapKit region is a box around that radius. Results outside
/// `searchRadius` are dropped.
@MainActor
@Observable
final class HotelSearchService {
    /// Hotels must fall inside this straight-line radius of the airport.
    static let searchRadius = Miles(5)

    /// Cap on results kept, nearest first. MapKit returns relevance order;
    /// we re-sort by distance and keep the closest.
    static let maxResults = 20

    var hotels: [Hotel] = []
    var state: SearchState = .idle

    func search(around airport: Airport) async {
        state = .loading
        hotels = []

        let request = MKLocalSearch.Request()
        request.naturalLanguageQuery = "hotels"
        request.region = searchRegion(center: airport.coordinate, radius: Self.searchRadius)
        request.resultTypes = .pointOfInterest
        request.pointOfInterestFilter = MKPointOfInterestFilter(including: [.hotel])

        do {
            let response = try await MKLocalSearch(request: request).start()
            var found: [Hotel] = []
            var seen = Set<String>()
            for item in response.mapItems {
                let hotel = Hotel(mapItem: item, airport: airport)
                guard hotel.distance <= Self.searchRadius else { continue }
                guard seen.insert(hotel.id).inserted else { continue }
                found.append(hotel)
            }
            found.sort { $0.distance < $1.distance }
            hotels = Array(found.prefix(Self.maxResults))
            state = hotels.isEmpty ? .empty : .loaded
        } catch {
            state = .failed(error.localizedDescription)
        }
    }
}
